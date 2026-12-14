"""WHM-style server management routes — admin only."""
import os
import subprocess
import shutil
import psutil
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User, UserRole
from app.core.deps import get_current_user

router = APIRouter(prefix="/server", tags=["Server"])

MANAGED_SERVICES = [
    "nginx", "mysql",
    "php8.1-fpm", "php8.2-fpm", "php8.3-fpm",
    "postfix", "dovecot", "proftpd",
    "pdns", "redis-server",
    "atlascp",
]


def _svc_exists(name: str) -> bool:
    """Return True if the systemd unit file is installed (even if stopped)."""
    r = subprocess.run(["systemctl", "cat", name], capture_output=True)
    return r.returncode == 0


def _require_admin(user: User):
    if user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Admin access required")


def _service_status(name: str) -> dict:
    r = subprocess.run(
        ["systemctl", "is-active", name],
        capture_output=True, text=True
    )
    state = r.stdout.strip()
    r2 = subprocess.run(
        ["systemctl", "is-enabled", name],
        capture_output=True, text=True
    )
    enabled = r2.stdout.strip() in ("enabled", "enabled-runtime")
    return {"name": name, "active": state == "active", "state": state, "enabled": enabled}


@router.get("/info")
async def server_info(user: User = Depends(get_current_user)):
    _require_admin(user)
    hostname = subprocess.run(["hostname", "-f"], capture_output=True, text=True).stdout.strip()
    kernel = subprocess.run(["uname", "-r"], capture_output=True, text=True).stdout.strip()
    os_release = {}
    try:
        with open("/etc/os-release") as f:
            for line in f:
                k, _, v = line.strip().partition("=")
                os_release[k] = v.strip('"')
    except FileNotFoundError:
        pass

    # get primary IP
    r = subprocess.run(["hostname", "-I"], capture_output=True, text=True)
    ips = r.stdout.strip().split()

    boot_time = datetime.fromtimestamp(psutil.boot_time(), tz=timezone.utc)
    uptime_secs = int((datetime.now(timezone.utc) - boot_time).total_seconds())
    uptime_str = f"{uptime_secs // 86400}d {(uptime_secs % 86400) // 3600}h {(uptime_secs % 3600) // 60}m"

    return {
        "hostname": hostname,
        "kernel": kernel,
        "os": os_release.get("PRETTY_NAME", "Linux"),
        "ips": ips,
        "uptime": uptime_str,
        "boot_time": boot_time.isoformat(),
        "cpu_count": psutil.cpu_count(),
        "panel_version": "1.0.0",
    }


@router.get("/stats")
async def server_stats(user: User = Depends(get_current_user)):
    _require_admin(user)
    cpu = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    disk = psutil.disk_usage("/")
    load = os.getloadavg()

    return {
        "cpu_percent": cpu,
        "cpu_load": {"1m": round(load[0], 2), "5m": round(load[1], 2), "15m": round(load[2], 2)},
        "memory": {
            "total": mem.total,
            "used": mem.used,
            "free": mem.available,
            "percent": mem.percent,
        },
        "swap": {
            "total": swap.total,
            "used": swap.used,
            "percent": swap.percent,
        },
        "disk": {
            "total": disk.total,
            "used": disk.used,
            "free": disk.free,
            "percent": disk.percent,
        },
    }


@router.get("/services")
async def list_services(user: User = Depends(get_current_user)):
    _require_admin(user)
    results = []
    for svc in MANAGED_SERVICES:
        if _svc_exists(svc):
            results.append(_service_status(svc))
    return results


class ServiceAction(BaseModel):
    action: str  # start | stop | restart | reload


@router.post("/services/{name}")
async def service_action(name: str, body: ServiceAction, user: User = Depends(get_current_user)):
    _require_admin(user)
    # whitelist service names
    allowed = {s.replace(".", "-") for s in MANAGED_SERVICES} | set(MANAGED_SERVICES)
    safe = name.replace("-", ".").lower()
    if name not in allowed and safe not in allowed:
        raise HTTPException(status_code=400, detail="Unknown service")
    if body.action not in ("start", "stop", "restart", "reload"):
        raise HTTPException(status_code=400, detail="Invalid action")
    r = subprocess.run(
        ["systemctl", body.action, name],
        capture_output=True, text=True
    )
    if r.returncode != 0:
        # try with alternate name
        alt = safe if name != safe else name
        r2 = subprocess.run(["systemctl", body.action, alt], capture_output=True, text=True)
        if r2.returncode != 0:
            raise HTTPException(status_code=500, detail=r2.stderr or r.stderr)
    return {"message": f"{name} {body.action}ed successfully", "service": _service_status(name)}


@router.get("/accounts")
async def list_all_accounts(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    _require_admin(user)
    result = await db.execute(select(User))
    users = result.scalars().all()
    out = []
    for u in users:
        disk = 0
        web_root = f"/var/www"
        try:
            if os.path.exists(web_root):
                r = subprocess.run(
                    ["du", "-sb", web_root],
                    capture_output=True, text=True, timeout=5
                )
                disk = int(r.stdout.split()[0]) if r.returncode == 0 else 0
        except Exception:
            pass
        out.append({
            "id": u.id, "username": u.username, "email": u.email,
            "role": u.role, "is_active": u.is_active,
            "is_suspended": u.is_suspended, "created_at": u.created_at,
            "disk_bytes": disk,
        })
    return out


@router.get("/disk-usage")
async def disk_usage(user: User = Depends(get_current_user)):
    _require_admin(user)
    web_root = "/var/www"
    rows = []
    if os.path.exists(web_root):
        for entry in os.scandir(web_root):
            if entry.is_dir():
                r = subprocess.run(
                    ["du", "-sb", entry.path],
                    capture_output=True, text=True, timeout=5
                )
                size = int(r.stdout.split()[0]) if r.returncode == 0 else 0
                rows.append({"path": entry.path, "name": entry.name, "bytes": size})
    rows.sort(key=lambda x: x["bytes"], reverse=True)
    return rows


@router.get("/logs/{log_type}")
async def get_logs(log_type: str, lines: int = 200, user: User = Depends(get_current_user)):
    _require_admin(user)
    log_map = {
        "nginx-error": "/var/log/nginx/error.log",
        "nginx-access": "/var/log/nginx/access.log",
        "mail": "/var/log/mail.log",
        "syslog": "/var/log/syslog",
        "auth": "/var/log/auth.log",
        "atlascp": None,  # use journalctl
    }
    if log_type not in log_map:
        raise HTTPException(status_code=400, detail="Unknown log type")

    if log_type == "atlascp":
        r = subprocess.run(
            ["journalctl", "-u", "atlascp", "-n", str(lines), "--no-pager"],
            capture_output=True, text=True
        )
        return {"log_type": log_type, "lines": r.stdout.splitlines()}

    path = log_map[log_type]
    if not path or not os.path.exists(path):
        return {"log_type": log_type, "lines": []}

    r = subprocess.run(
        ["tail", "-n", str(lines), path],
        capture_output=True, text=True
    )
    return {"log_type": log_type, "lines": r.stdout.splitlines()}


@router.get("/php-info")
async def php_info(user: User = Depends(get_current_user)):
    _require_admin(user)
    versions = {}
    for ver in ["7.4", "8.0", "8.1", "8.2", "8.3"]:
        binary = f"/usr/bin/php{ver}"
        if os.path.exists(binary):
            r = subprocess.run([binary, "-r", "echo phpversion();"], capture_output=True, text=True)
            fpm_active = subprocess.run(
                ["systemctl", "is-active", f"php{ver}-fpm"],
                capture_output=True, text=True
            ).stdout.strip() == "active"
            versions[ver] = {
                "installed": True,
                "version": r.stdout.strip(),
                "fpm_active": fpm_active,
                "socket": f"/run/php/php{ver}-fpm.sock",
            }
        else:
            versions[ver] = {"installed": False, "fpm_active": False}
    return versions


@router.get("/mysql-status")
async def mysql_status(user: User = Depends(get_current_user)):
    _require_admin(user)
    r = subprocess.run(
        ["mysql", "-u", "root", "-e", "SELECT VERSION(); SHOW STATUS LIKE 'Uptime'; SHOW STATUS LIKE 'Threads_connected';"],
        capture_output=True, text=True
    )
    return {"output": r.stdout, "error": r.stderr, "available": r.returncode == 0}


@router.get("/network")
async def network_info(user: User = Depends(get_current_user)):
    _require_admin(user)
    counters = psutil.net_io_counters(pernic=True)
    result = {}
    for nic, stats in counters.items():
        result[nic] = {
            "bytes_sent": stats.bytes_sent,
            "bytes_recv": stats.bytes_recv,
            "packets_sent": stats.packets_sent,
            "packets_recv": stats.packets_recv,
            "errin": stats.errin,
            "errout": stats.errout,
        }
    return result

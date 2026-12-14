import psutil
import os
import subprocess
import time
from datetime import datetime


def get_system_stats() -> dict:
    cpu = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    disk = psutil.disk_usage("/")
    net = psutil.net_io_counters()
    load = os.getloadavg()

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "cpu": {
            "percent": cpu,
            "count": psutil.cpu_count(),
            "count_logical": psutil.cpu_count(logical=True),
        },
        "memory": {
            "total_mb": round(mem.total / 1024 / 1024),
            "used_mb": round(mem.used / 1024 / 1024),
            "free_mb": round(mem.available / 1024 / 1024),
            "percent": mem.percent,
        },
        "swap": {
            "total_mb": round(swap.total / 1024 / 1024),
            "used_mb": round(swap.used / 1024 / 1024),
            "percent": swap.percent,
        },
        "disk": {
            "total_gb": round(disk.total / 1024 / 1024 / 1024, 1),
            "used_gb": round(disk.used / 1024 / 1024 / 1024, 1),
            "free_gb": round(disk.free / 1024 / 1024 / 1024, 1),
            "percent": disk.percent,
        },
        "network": {
            "bytes_sent_mb": round(net.bytes_sent / 1024 / 1024, 1),
            "bytes_recv_mb": round(net.bytes_recv / 1024 / 1024, 1),
        },
        "load_average": {"1m": load[0], "5m": load[1], "15m": load[2]},
    }


def get_disk_partitions() -> list[dict]:
    partitions = []
    for p in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(p.mountpoint)
            partitions.append({
                "device": p.device,
                "mountpoint": p.mountpoint,
                "fstype": p.fstype,
                "total_gb": round(usage.total / 1024 / 1024 / 1024, 1),
                "used_gb": round(usage.used / 1024 / 1024 / 1024, 1),
                "free_gb": round(usage.free / 1024 / 1024 / 1024, 1),
                "percent": usage.percent,
            })
        except PermissionError:
            pass
    return partitions


def get_top_processes(n: int = 10) -> list[dict]:
    processes = []
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status"]):
        try:
            processes.append(proc.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return sorted(processes, key=lambda x: x.get("cpu_percent", 0), reverse=True)[:n]


def get_service_status(services: list[str] = None) -> dict:
    if services is None:
        services = ["nginx", "postgresql", "mysql", "postfix", "dovecot", "proftpd", "atlascp", "fail2ban"]
    result = {}
    for svc in services:
        r = subprocess.run(["systemctl", "is-active", svc], capture_output=True, text=True)
        result[svc] = r.stdout.strip()
    return result


def get_nginx_stats() -> dict:
    result = subprocess.run(["nginx", "-v"], capture_output=True, text=True)
    version = result.stderr.strip().replace("nginx version: nginx/", "")
    connections = {}
    try:
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1/nginx_status", timeout=2) as r:
            body = r.read().decode()
            for line in body.splitlines():
                if "Active connections:" in line:
                    connections["active"] = int(line.split(":")[1].strip())
    except Exception:
        pass
    return {"version": version, "connections": connections}


def get_bandwidth_history(domain: str, lines: int = 1000) -> dict:
    log_file = f"/var/log/nginx/{domain}.access.log"
    if not os.path.exists(log_file):
        return {"domain": domain, "total_bytes": 0, "requests": 0}

    total_bytes = 0
    request_count = 0
    try:
        result = subprocess.run(
            ["tail", f"-{lines}", log_file],
            capture_output=True, text=True
        )
        for line in result.stdout.splitlines():
            parts = line.split('"')
            if len(parts) >= 5:
                size_part = parts[-1].strip().split()
                if size_part:
                    try:
                        total_bytes += int(size_part[-1])
                        request_count += 1
                    except ValueError:
                        pass
    except Exception:
        pass

    return {"domain": domain, "total_bytes": total_bytes, "requests": request_count,
            "total_mb": round(total_bytes / 1024 / 1024, 2)}

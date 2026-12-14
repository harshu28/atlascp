import os
import subprocess
from fastapi import APIRouter, Depends, HTTPException, Query
from app.core.deps import get_current_user, require_admin
from app.models.user import User

router = APIRouter(prefix="/logs", tags=["logs"])

NGINX_LOG_DIR = "/var/log/nginx"
SYSTEM_LOG_DIR = "/var/log"


def _tail_file(path: str, lines: int) -> list[str]:
    if not os.path.exists(path):
        return []
    result = subprocess.run(["tail", f"-{lines}", path], capture_output=True, text=True)
    return result.stdout.splitlines()


@router.get("/nginx/{domain}/access")
async def nginx_access_log(
    domain: str,
    lines: int = Query(100, le=1000),
    current_user: User = Depends(get_current_user)
):
    path = os.path.join(NGINX_LOG_DIR, f"{domain}.access.log")
    return {"domain": domain, "type": "access", "lines": _tail_file(path, lines)}


@router.get("/nginx/{domain}/error")
async def nginx_error_log(
    domain: str,
    lines: int = Query(100, le=1000),
    current_user: User = Depends(get_current_user)
):
    path = os.path.join(NGINX_LOG_DIR, f"{domain}.error.log")
    return {"domain": domain, "type": "error", "lines": _tail_file(path, lines)}


@router.get("/system/auth")
async def auth_log(lines: int = Query(100, le=500), _: User = Depends(require_admin)):
    return {"type": "auth", "lines": _tail_file("/var/log/auth.log", lines)}


@router.get("/system/syslog")
async def syslog(lines: int = Query(100, le=500), _: User = Depends(require_admin)):
    return {"type": "syslog", "lines": _tail_file("/var/log/syslog", lines)}


@router.get("/mail")
async def mail_log(lines: int = Query(100, le=500), _: User = Depends(require_admin)):
    return {"type": "mail", "lines": _tail_file("/var/log/mail.log", lines)}


@router.get("/atlascp")
async def atlascp_log(lines: int = Query(100, le=500), _: User = Depends(require_admin)):
    result = subprocess.run(["journalctl", "-u", "atlascp", f"-n{lines}", "--no-pager"], capture_output=True, text=True)
    return {"type": "atlascp", "lines": result.stdout.splitlines()}

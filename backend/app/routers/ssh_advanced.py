from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from app.core.deps import require_admin, get_current_user
from app.models.user import User
from app.services import ssh_restrictions as ssh_svc

router = APIRouter(prefix="/ssh-advanced", tags=["SSH Advanced"])

class SFTPOnlyRequest(BaseModel):
    username: str
    chroot_dir: Optional[str] = None

class RestrictedShellRequest(BaseModel):
    username: str
    allowed_commands: Optional[List[str]] = None

class IPAllowlistRequest(BaseModel):
    username: str
    allowed_ips: List[str]

class SessionLimitsRequest(BaseModel):
    username: str
    max_sessions: int = 2
    max_logins: int = 3

class PortKnockingRequest(BaseModel):
    sequence: Optional[List[int]] = None

@router.get("/config/{username}")
async def get_config(username: str, _: User = Depends(require_admin)):
    return ssh_svc.get_user_ssh_config(username)

@router.post("/sftp-only")
async def set_sftp_only(body: SFTPOnlyRequest, _: User = Depends(require_admin)):
    return ssh_svc.set_sftp_only(body.username, body.chroot_dir)

@router.post("/restricted-shell")
async def set_restricted_shell(body: RestrictedShellRequest, _: User = Depends(require_admin)):
    return ssh_svc.set_restricted_shell(body.username, body.allowed_commands)

@router.post("/full-access/{username}")
async def restore_full_access(username: str, _: User = Depends(require_admin)):
    return ssh_svc.set_shell_access_full(username)

@router.post("/ip-allowlist")
async def set_ip_allowlist(body: IPAllowlistRequest, _: User = Depends(require_admin)):
    return ssh_svc.set_ip_allowlist(body.username, body.allowed_ips)

@router.post("/session-limits")
async def set_session_limits(body: SessionLimitsRequest, _: User = Depends(require_admin)):
    return ssh_svc.set_session_limits(body.username, body.max_sessions, body.max_logins)

@router.post("/disable/{username}")
async def disable_ssh(username: str, _: User = Depends(require_admin)):
    return ssh_svc.disable_ssh_entirely(username)

@router.post("/port-knocking")
async def enable_port_knocking(body: PortKnockingRequest, _: User = Depends(require_admin)):
    return ssh_svc.enable_port_knocking(body.sequence)

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.core.deps import get_current_user, require_admin
from app.models.user import User
from app.services import resource_limits as rl_svc

router = APIRouter(prefix="/resource-limits", tags=["Resource Limits (cgroups v2)"])

class ResourceLimits(BaseModel):
    username: str
    cpu_percent: int = 0
    memory_mb: int = 0
    disk_quota_gb: float = 0
    max_procs: int = 0
    io_read_mbps: int = 0
    io_write_mbps: int = 0

@router.get("/")
async def list_limits(_: User = Depends(require_admin)):
    return rl_svc.get_all_limits()

@router.get("/usage/{username}")
async def get_usage(username: str, _: User = Depends(require_admin)):
    return rl_svc.get_user_usage(username)

@router.post("/set")
async def set_limits(body: ResourceLimits, _: User = Depends(require_admin)):
    results = {}
    if body.cpu_percent > 0:
        results["cpu"] = rl_svc.set_cpu_limit(body.username, body.cpu_percent)
    if body.memory_mb > 0:
        results["memory"] = rl_svc.set_memory_limit(body.username, body.memory_mb)
    if body.max_procs > 0:
        results["procs"] = rl_svc.set_process_limit(body.username, body.max_procs)
    if body.disk_quota_gb > 0:
        results["disk"] = rl_svc.set_disk_quota(body.username, body.disk_quota_gb)
    if body.io_read_mbps > 0 or body.io_write_mbps > 0:
        results["io"] = rl_svc.set_io_limit(body.username, body.io_read_mbps, body.io_write_mbps)
    rl_svc.save_limits(body.username, body.dict())
    return {"message": "Limits applied", "results": results}

@router.delete("/{username}")
async def remove_limits(username: str, _: User = Depends(require_admin)):
    rl_svc.delete_user_cgroup(username)
    all_limits = rl_svc.get_all_limits()
    all_limits.pop(username, None)
    import json, os
    with open("/etc/atlascp/resource_limits.conf", "w") as f:
        json.dump(all_limits, f, indent=2)
    return {"message": f"All resource limits removed for {username}"}

@router.get("/my-usage")
async def my_usage(user: User = Depends(get_current_user)):
    return rl_svc.get_user_usage(user.username)

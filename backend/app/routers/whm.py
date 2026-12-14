from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.core.deps import require_admin, get_current_user
from app.models.user import User
from app.services import whm_service

router = APIRouter(prefix="/whm", tags=["WHM / Server Management"])

class HostnameSet(BaseModel):
    hostname: str

class ServiceAction(BaseModel):
    service: str

class AccountAction(BaseModel):
    username: str

@router.get("/server-info")
async def server_info(_: User = Depends(require_admin)):
    return whm_service.get_server_info()

@router.post("/hostname")
async def set_hostname(body: HostnameSet, _: User = Depends(require_admin)):
    return whm_service.set_hostname(body.hostname)

@router.get("/services")
async def services(_: User = Depends(require_admin)):
    return whm_service.get_service_status()

@router.post("/services/restart")
async def restart_service(body: ServiceAction, _: User = Depends(require_admin)):
    return whm_service.restart_service(body.service)

@router.get("/ip-list")
async def ip_list(_: User = Depends(require_admin)):
    return {"ips": whm_service.get_ip_list()}

@router.get("/disk-usage")
async def disk_usage(_: User = Depends(require_admin)):
    return whm_service.get_disk_usage()

@router.post("/accounts/suspend")
async def suspend(body: AccountAction, _: User = Depends(require_admin)):
    return whm_service.suspend_account(body.username)

@router.post("/accounts/unsuspend")
async def unsuspend(body: AccountAction, _: User = Depends(require_admin)):
    return whm_service.unsuspend_account(body.username)

@router.get("/nginx-config")
async def nginx_config(_: User = Depends(require_admin)):
    return whm_service.get_nginx_config()

@router.get("/nginx-test")
async def nginx_test(_: User = Depends(require_admin)):
    return whm_service.test_nginx()

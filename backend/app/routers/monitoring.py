from fastapi import APIRouter, Depends
from app.core.deps import require_admin, get_current_user
from app.models.user import User
from app.services import monitoring as mon_service

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/stats")
async def system_stats(_: User = Depends(require_admin)):
    return mon_service.get_system_stats()


@router.get("/disk")
async def disk_partitions(_: User = Depends(require_admin)):
    return mon_service.get_disk_partitions()


@router.get("/processes")
async def top_processes(n: int = 10, _: User = Depends(require_admin)):
    return mon_service.get_top_processes(n)


@router.get("/services")
async def service_status(_: User = Depends(require_admin)):
    return mon_service.get_service_status()


@router.get("/nginx")
async def nginx_stats(_: User = Depends(require_admin)):
    return mon_service.get_nginx_stats()


@router.get("/bandwidth/{domain}")
async def domain_bandwidth(domain: str, current_user: User = Depends(get_current_user)):
    return mon_service.get_bandwidth_history(domain)

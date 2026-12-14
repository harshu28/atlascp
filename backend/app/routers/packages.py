from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User
from app.models.package import Package
from app.core.deps import get_current_user, require_admin

router = APIRouter(prefix="/packages", tags=["Packages"])


class PackageCreate(BaseModel):
    name: str
    description: str | None = None
    max_domains: int = 1
    max_subdomains: int = 5
    max_email_accounts: int = 5
    max_databases: int = 2
    max_ftp_accounts: int = 2
    max_cron_jobs: int = 5
    disk_quota_mb: int = 1024
    bandwidth_quota_gb: int = 10
    allow_shell: bool = False
    allow_ssl: bool = True


@router.get("/")
async def list_packages(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Package).where(Package.is_active == True))
    return result.scalars().all()


@router.post("/", status_code=201)
async def create_package(body: PackageCreate, db: AsyncSession = Depends(get_db), admin: User = Depends(require_admin)):
    pkg = Package(**body.model_dump())
    db.add(pkg)
    await db.commit()
    return pkg


@router.put("/{pkg_id}")
async def update_package(pkg_id: int, body: PackageCreate, db: AsyncSession = Depends(get_db), admin: User = Depends(require_admin)):
    result = await db.execute(select(Package).where(Package.id == pkg_id))
    pkg = result.scalar_one_or_none()
    if not pkg:
        raise HTTPException(status_code=404)
    for k, v in body.model_dump().items():
        setattr(pkg, k, v)
    await db.commit()
    return pkg


@router.delete("/{pkg_id}")
async def delete_package(pkg_id: int, db: AsyncSession = Depends(get_db), admin: User = Depends(require_admin)):
    result = await db.execute(select(Package).where(Package.id == pkg_id))
    pkg = result.scalar_one_or_none()
    if not pkg:
        raise HTTPException(status_code=404)
    pkg.is_active = False
    await db.commit()
    return {"message": "Package deactivated"}

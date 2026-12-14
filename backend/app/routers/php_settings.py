from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.core.deps import get_current_user, require_admin
from app.models.user import User
from app.models.domain import Domain
from app.services import php_service, easyapache_service

router = APIRouter(prefix="/php", tags=["PHP Settings"])

class PHPIniSettings(BaseModel):
    domain_id: int
    php_version: str
    settings: dict

class ExtensionAction(BaseModel):
    php_version: str
    extension: str

class GlobalINISet(BaseModel):
    php_version: str
    key: str
    value: str

@router.get("/versions")
async def php_versions():
    return easyapache_service.get_installed_php_versions()

@router.get("/extensions/{php_version}")
async def extensions(php_version: str, _: User = Depends(require_admin)):
    return easyapache_service.get_extensions(php_version)

@router.post("/extensions/install")
async def install_ext(body: ExtensionAction, _: User = Depends(require_admin)):
    return easyapache_service.install_extension(body.php_version, body.extension)

@router.post("/extensions/remove")
async def remove_ext(body: ExtensionAction, _: User = Depends(require_admin)):
    return easyapache_service.remove_extension(body.php_version, body.extension)

@router.get("/global-ini/{php_version}")
async def global_ini(php_version: str, _: User = Depends(require_admin)):
    return easyapache_service.get_global_php_ini(php_version)

@router.post("/global-ini")
async def set_global_ini(body: GlobalINISet, _: User = Depends(require_admin)):
    return easyapache_service.set_global_php_ini(body.php_version, body.key, body.value)

@router.post("/domain-ini")
async def set_domain_ini(body: PHPIniSettings, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    php_service.set_php_ini(domain.domain_name, body.php_version, body.settings)
    return {"message": "PHP INI settings applied"}

@router.get("/install-version/{version}")
async def install_php_version(version: str, _: User = Depends(require_admin)):
    return easyapache_service.install_php_version(version)

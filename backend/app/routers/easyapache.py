from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.deps import require_admin
from app.models.user import User
from app.services import easyapache_service

router = APIRouter(prefix="/easyapache", tags=["EasyApache / PHP Manager"])

class InstallPHP(BaseModel):
    version: str

class PHPExtAction(BaseModel):
    php_version: str
    extension: str

class GlobalINI(BaseModel):
    php_version: str
    key: str
    value: str

@router.get("/php-versions")
async def php_versions(_: User = Depends(require_admin)):
    return easyapache_service.get_installed_php_versions()

@router.post("/php-versions/install")
async def install_php(body: InstallPHP, _: User = Depends(require_admin)):
    return easyapache_service.install_php_version(body.version)

@router.post("/php-versions/remove")
async def remove_php(body: InstallPHP, _: User = Depends(require_admin)):
    return easyapache_service.remove_php_version(body.version)

@router.get("/extensions/{php_version}")
async def list_extensions(php_version: str, _: User = Depends(require_admin)):
    return easyapache_service.get_extensions(php_version)

@router.post("/extensions/install")
async def install_ext(body: PHPExtAction, _: User = Depends(require_admin)):
    return easyapache_service.install_extension(body.php_version, body.extension)

@router.post("/extensions/remove")
async def remove_ext(body: PHPExtAction, _: User = Depends(require_admin)):
    return easyapache_service.remove_extension(body.php_version, body.extension)

@router.get("/global-ini/{php_version}")
async def get_ini(php_version: str, _: User = Depends(require_admin)):
    return easyapache_service.get_global_php_ini(php_version)

@router.post("/global-ini")
async def set_ini(body: GlobalINI, _: User = Depends(require_admin)):
    return easyapache_service.set_global_php_ini(body.php_version, body.key, body.value)

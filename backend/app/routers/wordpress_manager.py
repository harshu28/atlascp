from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.app_install import AppInstall, AppType
from app.services.apps import get_wp_info, wp_update_core, wp_update_plugins, wp_list_plugins

router = APIRouter(prefix="/wordpress-manager", tags=["WordPress Manager"])

@router.get("/")
async def list_wp_sites(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(AppInstall).where(AppInstall.user_id == user.id, AppInstall.app_type == AppType.wordpress))
    sites = r.scalars().all()
    result = []
    for site in sites:
        info = get_wp_info(site.install_path)
        result.append({"id": site.id, "app_url": site.app_url, "install_path": site.install_path,
                       "version": info["version"], "plugin_updates": info["plugin_updates"],
                       "theme_updates": info["theme_updates"]})
    return result

@router.post("/{install_id}/update-core")
async def update_core(install_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(AppInstall).where(AppInstall.id == install_id, AppInstall.user_id == user.id))
    site = r.scalar_one_or_none()
    if not site: raise HTTPException(404, "Install not found")
    return wp_update_core(site.install_path)

@router.post("/{install_id}/update-plugins")
async def update_plugins(install_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(AppInstall).where(AppInstall.id == install_id, AppInstall.user_id == user.id))
    site = r.scalar_one_or_none()
    if not site: raise HTTPException(404, "Install not found")
    return wp_update_plugins(site.install_path)

@router.get("/{install_id}/plugins")
async def list_plugins(install_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(AppInstall).where(AppInstall.id == install_id, AppInstall.user_id == user.id))
    site = r.scalar_one_or_none()
    if not site: raise HTTPException(404, "Install not found")
    return wp_list_plugins(site.install_path)

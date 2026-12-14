from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
import secrets, string

from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.models.app_install import AppInstall, AppType
from app.services import apps as apps_service

router = APIRouter(prefix="/apps", tags=["apps"])


class WordPressInstall(BaseModel):
    domain_id: int
    install_path: Optional[str] = "public_html"
    site_title: str
    admin_user: str
    admin_email: str


class AppUninstall(BaseModel):
    app_install_id: int


@router.get("/available")
async def list_available_apps():
    return apps_service.list_available_apps()


@router.get("/")
async def list_installs(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(AppInstall).where(AppInstall.user_id == current_user.id))
    return result.scalars().all()


@router.post("/wordpress")
async def install_wordpress(
    payload: WordPressInstall,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Domain).where(Domain.id == payload.domain_id, Domain.user_id == current_user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(404, "Domain not found")

    install_path = f"{domain.document_root}/{payload.install_path}".rstrip("/")
    suffix = ''.join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(6))
    db_name = f"{current_user.username}_{suffix}"
    db_user = f"{current_user.username}_{suffix}"
    db_password = secrets.token_urlsafe(16)

    try:
        info = apps_service.install_wordpress(
            domain=domain.domain_name,
            install_path=install_path,
            db_name=db_name,
            db_user=db_user,
            db_password=db_password,
            site_title=payload.site_title,
            admin_user=payload.admin_user,
            admin_password=secrets.token_urlsafe(12),
            admin_email=payload.admin_email,
        )
    except Exception as e:
        raise HTTPException(500, f"Install failed: {str(e)}")

    app_install = AppInstall(
        user_id=current_user.id,
        domain_id=domain.id,
        app_type=AppType.wordpress,
        install_path=install_path,
        db_name=db_name,
        db_user=db_user,
        app_url=info["app_url"],
        version="latest",
    )
    db.add(app_install)
    await db.commit()
    await db.refresh(app_install)
    return {"id": app_install.id, **info}


class GenericInstall(BaseModel):
    domain_id: int
    site_title: str
    admin_user: str
    admin_email: str
    install_path: Optional[str] = "public_html"

@router.post("/drupal")
async def install_drupal(payload: GenericInstall, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Domain).where(Domain.id == payload.domain_id, Domain.user_id == current_user.id))
    domain = result.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    suffix = secrets.token_hex(4)
    db_name = f"{current_user.username}_{suffix}"
    db_password = secrets.token_urlsafe(16)
    try:
        info = apps_service.install_drupal(domain.domain_name, f"{domain.document_root}/{payload.install_path}",
                                           db_name, db_name, db_password, payload.site_title, payload.admin_user,
                                           secrets.token_urlsafe(12), payload.admin_email)
    except Exception as e:
        raise HTTPException(500, f"Install failed: {str(e)}")
    app_install = AppInstall(user_id=current_user.id, domain_id=domain.id, app_type=AppType.drupal,
                              install_path=f"{domain.document_root}/{payload.install_path}",
                              db_name=db_name, db_user=db_name, app_url=info.get("app_url",""), version="latest")
    db.add(app_install); await db.commit(); await db.refresh(app_install)
    return {"id": app_install.id, **info}

@router.post("/ghost")
async def install_ghost(payload: GenericInstall, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Domain).where(Domain.id == payload.domain_id, Domain.user_id == current_user.id))
    domain = result.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    info = apps_service.install_ghost(domain.domain_name, payload.admin_email)
    app_install = AppInstall(user_id=current_user.id, domain_id=domain.id, app_type=AppType.wordpress,
                              install_path=f"/home/{current_user.username}/ghost/{domain.domain_name}",
                              db_name="", db_user="", app_url=f"https://{domain.domain_name}", version="latest")
    db.add(app_install); await db.commit()
    return info

@router.post("/opencart")
async def install_opencart(payload: GenericInstall, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Domain).where(Domain.id == payload.domain_id, Domain.user_id == current_user.id))
    domain = result.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    suffix = secrets.token_hex(4); db_name = f"{current_user.username}_{suffix}"; db_pass = secrets.token_urlsafe(16)
    info = apps_service.install_opencart(domain.domain_name, f"{domain.document_root}/{payload.install_path}", db_name, db_pass)
    app_install = AppInstall(user_id=current_user.id, domain_id=domain.id, app_type=AppType.wordpress,
                              install_path=f"{domain.document_root}/{payload.install_path}",
                              db_name=db_name, db_user=db_name, app_url=f"https://{domain.domain_name}", version="latest")
    db.add(app_install); await db.commit()
    return info

@router.delete("/{app_id}")
async def uninstall_app(
    app_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(AppInstall).where(AppInstall.id == app_id, AppInstall.user_id == current_user.id))
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(404, "App not found")

    apps_service.uninstall_app(app.install_path, app.db_name, app.db_user)
    await db.delete(app)
    await db.commit()
    return {"message": "Uninstalled"}

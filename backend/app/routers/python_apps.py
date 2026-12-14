from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.services import python_service

router = APIRouter(prefix="/python-apps", tags=["Python Apps"])

class PythonAppCreate(BaseModel):
    domain_id: int
    app_name: str
    entry_file: str = "app:app"
    port: int
    python_version: str = "3.11"
    venv_path: Optional[str] = None

@router.get("/")
async def list_apps(user: User = Depends(get_current_user)):
    return python_service.list_apps(user.username)

@router.post("/", status_code=201)
async def create_app(body: PythonAppCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    result = python_service.create_app(user.username, body.app_name, body.entry_file,
                                       body.port, body.python_version, body.venv_path)
    if result.get("success"):
        python_service.setup_nginx_proxy(domain.domain_name, body.port)
    return result

@router.post("/{app_name}/restart")
async def restart(app_name: str, user: User = Depends(get_current_user)):
    return python_service.restart_app(user.username, app_name)

@router.post("/{app_name}/stop")
async def stop(app_name: str, user: User = Depends(get_current_user)):
    return python_service.stop_app(user.username, app_name)

@router.delete("/{app_name}")
async def delete(app_name: str, user: User = Depends(get_current_user)):
    return python_service.delete_app(user.username, app_name)

@router.get("/{app_name}/logs")
async def logs(app_name: str, lines: int = 50, user: User = Depends(get_current_user)):
    return python_service.get_logs(user.username, app_name, lines)

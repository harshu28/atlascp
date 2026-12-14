from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import os

from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.backup import Backup, BackupType, BackupStatus, BackupDestination
from app.services import backup as backup_service

router = APIRouter(prefix="/backups", tags=["backups"])


class CreateBackup(BaseModel):
    backup_type: BackupType = BackupType.full
    domain: Optional[str] = None
    db_name: Optional[str] = None


class S3Config(BaseModel):
    backup_id: int
    bucket: str
    key: str
    aws_access_key: str
    aws_secret_key: str
    region: str = "us-east-1"


@router.get("/")
async def list_backups(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Backup).where(Backup.user_id == current_user.id).order_by(Backup.created_at.desc()))
    return result.scalars().all()


@router.post("/")
async def create_backup(
    payload: CreateBackup,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    backup = Backup(
        user_id=current_user.id,
        name=f"backup_{payload.backup_type}_{current_user.username}",
        backup_type=payload.backup_type,
        status=BackupStatus.running,
    )
    db.add(backup)
    await db.commit()
    await db.refresh(backup)

    try:
        if payload.backup_type == BackupType.full:
            info = backup_service.create_full_backup(current_user.id, current_user.username)
        elif payload.backup_type == BackupType.files_only:
            if not payload.domain:
                raise HTTPException(400, "domain required for files_only backup")
            from app.config import settings
            doc_root = os.path.join(settings.web_root, payload.domain)
            info = backup_service.create_files_backup(current_user.id, current_user.username, payload.domain, doc_root)
        elif payload.backup_type == BackupType.db_only:
            if not payload.db_name:
                raise HTTPException(400, "db_name required for db_only backup")
            info = backup_service.create_db_backup(current_user.id, payload.db_name)

        backup.name = info["name"]
        backup.file_path = info["file_path"]
        backup.file_size_bytes = info["file_size_bytes"]
        backup.status = BackupStatus.completed
        backup.completed_at = datetime.utcnow()
    except Exception as e:
        backup.status = BackupStatus.failed
        backup.error_message = str(e)

    await db.commit()
    await db.refresh(backup)
    return backup


@router.get("/{backup_id}/download")
async def download_backup(
    backup_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Backup).where(Backup.id == backup_id, Backup.user_id == current_user.id))
    backup = result.scalar_one_or_none()
    if not backup or not backup.file_path:
        raise HTTPException(404, "Backup not found")
    if not os.path.exists(backup.file_path):
        raise HTTPException(404, "Backup file missing on disk")
    return FileResponse(backup.file_path, filename=backup.name, media_type="application/octet-stream")


@router.post("/{backup_id}/upload-s3")
async def upload_to_s3(
    backup_id: int,
    config: S3Config,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Backup).where(Backup.id == backup_id, Backup.user_id == current_user.id))
    backup = result.scalar_one_or_none()
    if not backup or not backup.file_path:
        raise HTTPException(404, "Backup not found")

    s3_path = backup_service.upload_to_s3(
        backup.file_path, config.bucket, config.key,
        config.aws_access_key, config.aws_secret_key, config.region
    )
    backup.s3_key = s3_path
    backup.destination = BackupDestination.s3
    await db.commit()
    return {"s3_path": s3_path}


@router.delete("/{backup_id}")
async def delete_backup(
    backup_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Backup).where(Backup.id == backup_id, Backup.user_id == current_user.id))
    backup = result.scalar_one_or_none()
    if not backup:
        raise HTTPException(404, "Backup not found")
    if backup.file_path:
        backup_service.delete_backup(backup.file_path)
    await db.delete(backup)
    await db.commit()
    return {"message": "Deleted"}

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User
from app.models.cron_job import CronJob
from app.core.deps import get_current_user
from app.services import cron_service

router = APIRouter(prefix="/cron", tags=["Cron"])


class CronCreate(BaseModel):
    command: str
    minute: str = "0"
    hour: str = "0"
    day_of_month: str = "*"
    month: str = "*"
    day_of_week: str = "*"
    comment: str | None = None


@router.get("/")
async def list_cron_jobs(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(CronJob).where(CronJob.user_id == user.id))
    return result.scalars().all()


@router.post("/", status_code=201)
async def create_cron_job(body: CronCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    job = CronJob(
        user_id=user.id,
        command=body.command,
        minute=body.minute, hour=body.hour,
        day_of_month=body.day_of_month, month=body.month, day_of_week=body.day_of_week,
        comment=body.comment,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    cron_service.add_cron_job(user.username, job.schedule, body.command, job.id)
    return job


@router.delete("/{job_id}")
async def delete_cron_job(job_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(CronJob).where(CronJob.id == job_id, CronJob.user_id == user.id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404)
    cron_service.remove_cron_job(user.username, job.id)
    await db.delete(job)
    await db.commit()
    return {"message": "Cron job deleted"}

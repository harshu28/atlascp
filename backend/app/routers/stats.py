from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.services import webalizer_service

router = APIRouter(prefix="/stats", tags=["Web Statistics"])


@router.get("/")
async def list_stats(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.user_id == user.id))
    domains = r.scalars().all()
    return [{"domain_id": d.id, "domain_name": d.domain_name,
             "webalizer_url": f"/api/stats/{d.id}/webalizer",
             "awstats_url": f"/api/stats/{d.id}/awstats"} for d in domains]


@router.get("/{domain_id}/webalizer")
async def webalizer_stats(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    return webalizer_service.generate_stats(domain.domain_name)

@router.get("/{domain_id}/awstats")
async def awstats(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    return webalizer_service.get_awstats_data(domain.domain_name)

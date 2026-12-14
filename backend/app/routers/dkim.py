from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.services import dkim_service
from app.config import settings

router = APIRouter(prefix="/dkim", tags=["DKIM / Email Auth"])


@router.get("/")
async def list_dkim(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.user_id == user.id))
    domains = r.scalars().all()
    return [{"domain_id": d.id, "domain_name": d.domain_name,
             **dkim_service.get_dkim_status(d.domain_name)} for d in domains]


class DKIMSetup(BaseModel):
    domain_id: int
    selector: str = "default"

class PublishDNS(BaseModel):
    domain_id: int
    selector: str = "default"
    public_key: str
    mail_server_ip: str
    dmarc_email: str

@router.get("/{domain_id}")
async def dkim_status(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    return dkim_service.get_dkim_status(domain.domain_name)

@router.post("/generate")
async def generate_keys(body: DKIMSetup, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    info = dkim_service.generate_dkim_keys(domain.domain_name, body.selector)
    dkim_service.configure_opendkim(domain.domain_name, body.selector)
    return info

@router.post("/publish-dns")
async def publish_dns(body: PublishDNS, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")
    dkim_service.publish_dns_records(domain.domain_name, body.selector, body.public_key,
                                     body.mail_server_ip, body.dmarc_email)
    return {"message": "DKIM, SPF, and DMARC records published to DNS"}

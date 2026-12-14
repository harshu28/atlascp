from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User
from app.models.domain import Domain
from app.models.dns_record import DNSRecord, DNSRecordType
from app.core.deps import get_current_user
from app.services import powerdns

router = APIRouter(prefix="/dns", tags=["DNS"])


class RecordCreate(BaseModel):
    name: str
    record_type: DNSRecordType
    content: str
    ttl: int = 3600
    priority: int | None = None


@router.get("/{domain_id}/records")
async def list_records(domain_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    domain = await _get_domain(domain_id, user.id, db)
    result = await db.execute(select(DNSRecord).where(DNSRecord.domain_id == domain_id))
    return result.scalars().all()


@router.post("/{domain_id}/records", status_code=201)
async def add_record(domain_id: int, body: RecordCreate,
                     db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    domain = await _get_domain(domain_id, user.id, db)
    name = body.name if body.name.endswith(".") else f"{body.name}.{domain.domain_name}"
    powerdns.add_record(domain.domain_name, name, body.record_type.value, body.content, body.ttl, body.priority)
    record = DNSRecord(domain_id=domain_id, name=name, record_type=body.record_type,
                       content=body.content, ttl=body.ttl, priority=body.priority)
    db.add(record)
    await db.commit()
    return record


@router.delete("/{domain_id}/records/{record_id}")
async def delete_record(domain_id: int, record_id: int,
                         db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    domain = await _get_domain(domain_id, user.id, db)
    result = await db.execute(select(DNSRecord).where(DNSRecord.id == record_id, DNSRecord.domain_id == domain_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404)
    powerdns.delete_record(domain.domain_name, record.name, record.record_type.value)
    await db.delete(record)
    await db.commit()
    return {"message": "Record deleted"}


async def _get_domain(domain_id: int, user_id: int, db: AsyncSession) -> Domain:
    result = await db.execute(select(Domain).where(Domain.id == domain_id, Domain.user_id == user_id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")
    return domain

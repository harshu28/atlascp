from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
import secrets
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.domain import Domain
from app.models.mailing_list import MailingList, MailingListMember, ListPolicy
from app.services import mailman_service

router = APIRouter(prefix="/mailing-lists", tags=["Mailing Lists"])

class ListCreate(BaseModel):
    domain_id: int
    list_name: str
    description: Optional[str] = None
    policy: ListPolicy = ListPolicy.open
    admin_email: str

class MemberAdd(BaseModel):
    email: str

@router.get("/")
async def list_all(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(MailingList).where(MailingList.user_id == user.id))
    return r.scalars().all()

@router.post("/", status_code=201)
async def create_list(body: ListCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = r.scalar_one_or_none()
    if not domain: raise HTTPException(404, "Domain not found")

    list_email = f"{body.list_name}@{domain.domain_name}"
    admin_pass = secrets.token_urlsafe(12)
    try:
        mailman_service.create_list(body.list_name, domain.domain_name, body.admin_email, admin_pass)
    except Exception as e:
        raise HTTPException(500, f"Mailman error: {e}")

    ml = MailingList(user_id=user.id, domain_id=domain.id, list_name=body.list_name,
                     list_email=list_email, description=body.description, policy=body.policy)
    db.add(ml); await db.commit(); await db.refresh(ml)
    return {**ml.__dict__, "admin_password": admin_pass}

@router.delete("/{list_id}")
async def delete_list(list_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(MailingList).where(MailingList.id == list_id, MailingList.user_id == user.id))
    ml = r.scalar_one_or_none()
    if not ml: raise HTTPException(404, "List not found")
    try: mailman_service.delete_list(ml.list_name)
    except Exception: pass
    await db.delete(ml); await db.commit()
    return {"message": "Deleted"}

@router.get("/{list_id}/members")
async def get_members(list_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(MailingList).where(MailingList.id == list_id, MailingList.user_id == user.id))
    ml = r.scalar_one_or_none()
    if not ml: raise HTTPException(404, "List not found")
    return mailman_service.list_members(ml.list_name)

@router.post("/{list_id}/members")
async def add_member(list_id: int, body: MemberAdd, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(MailingList).where(MailingList.id == list_id, MailingList.user_id == user.id))
    ml = r.scalar_one_or_none()
    if not ml: raise HTTPException(404, "List not found")
    mailman_service.add_member(ml.list_name, body.email)
    return {"message": f"Added {body.email}"}

@router.delete("/{list_id}/members/{email}")
async def remove_member(list_id: int, email: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(MailingList).where(MailingList.id == list_id, MailingList.user_id == user.id))
    ml = r.scalar_one_or_none()
    if not ml: raise HTTPException(404, "List not found")
    mailman_service.remove_member(ml.list_name, email)
    return {"message": f"Removed {email}"}

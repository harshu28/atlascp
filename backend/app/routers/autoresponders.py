from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.email_autoresponder import EmailAutoresponder

router = APIRouter(prefix="/autoresponders", tags=["Email Autoresponders"])

class AutoresponderCreate(BaseModel):
    email: str
    subject: str
    body: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

@router.get("/")
async def list_all(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(EmailAutoresponder).where(EmailAutoresponder.user_id == user.id))
    return r.scalars().all()

@router.post("/", status_code=201)
async def create(body: AutoresponderCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    ar = EmailAutoresponder(user_id=user.id, email=body.email, subject=body.subject,
                             body=body.body, start_date=body.start_date, end_date=body.end_date)
    db.add(ar); await db.commit(); await db.refresh(ar)
    _write_sieve_rule(body.email, body.subject, body.body)
    return ar

@router.put("/{ar_id}")
async def update(ar_id: int, body: AutoresponderCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(EmailAutoresponder).where(EmailAutoresponder.id == ar_id, EmailAutoresponder.user_id == user.id))
    ar = r.scalar_one_or_none()
    if not ar: raise HTTPException(404, "Not found")
    ar.subject = body.subject; ar.body = body.body
    ar.start_date = body.start_date; ar.end_date = body.end_date
    await db.commit()
    _write_sieve_rule(ar.email, body.subject, body.body)
    return ar

@router.delete("/{ar_id}")
async def delete(ar_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(EmailAutoresponder).where(EmailAutoresponder.id == ar_id, EmailAutoresponder.user_id == user.id))
    ar = r.scalar_one_or_none()
    if not ar: raise HTTPException(404, "Not found")
    _remove_sieve_rule(ar.email)
    await db.delete(ar); await db.commit()
    return {"message": "Deleted"}

def _write_sieve_rule(email: str, subject: str, body: str):
    local = email.split("@")[0]
    sieve_path = f"/var/mail/vhosts/{email.split('@')[1]}/{local}/.dovecot.sieve"
    import os; os.makedirs(os.path.dirname(sieve_path), exist_ok=True)
    rule = f"""require ["vacation"];
vacation :subject "{subject}" "{body}";
"""
    with open(sieve_path, "w") as f:
        f.write(rule)

def _remove_sieve_rule(email: str):
    import os
    local = email.split("@")[0]
    sieve_path = f"/var/mail/vhosts/{email.split('@')[1]}/{local}/.dovecot.sieve"
    if os.path.exists(sieve_path):
        os.remove(sieve_path)

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr

from app.database import get_db
from app.models.user import User
from app.models.domain import Domain
from app.models.email_account import EmailAccount, EmailForwarder
from app.core.deps import get_current_user
from app.core.security import get_password_hash
from app.services import email_service

router = APIRouter(prefix="/email", tags=["Email"])


class EmailCreate(BaseModel):
    domain_id: int
    local_part: str
    password: str
    quota_mb: int = 500


class ForwarderCreate(BaseModel):
    source_email: EmailStr
    destination_email: EmailStr


@router.get("/accounts")
async def list_email_accounts(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(EmailAccount).where(EmailAccount.user_id == user.id))
    return result.scalars().all()


@router.post("/accounts", status_code=201)
async def create_email_account(body: EmailCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = result.scalar_one_or_none()
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")

    email_addr = f"{body.local_part}@{domain.domain_name}"
    account = EmailAccount(
        user_id=user.id, domain_id=body.domain_id,
        local_part=body.local_part,
        hashed_password=get_password_hash(body.password),
        quota_mb=body.quota_mb,
    )
    db.add(account)
    await db.commit()

    email_service.add_mailbox(email_addr, body.password, body.quota_mb)
    return account


@router.delete("/accounts/{account_id}")
async def delete_email_account(account_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(EmailAccount).where(EmailAccount.id == account_id, EmailAccount.user_id == user.id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404)
    domain_result = await db.execute(select(Domain).where(Domain.id == account.domain_id))
    domain = domain_result.scalar_one()
    email_service.remove_mailbox(f"{account.local_part}@{domain.domain_name}")
    await db.delete(account)
    await db.commit()
    return {"message": "Email account deleted"}


@router.get("/forwarders")
async def list_forwarders(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(EmailForwarder).where(EmailForwarder.user_id == user.id))
    return result.scalars().all()


@router.post("/forwarders", status_code=201)
async def create_forwarder(body: ForwarderCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    fwd = EmailForwarder(user_id=user.id, source_email=body.source_email, destination_email=body.destination_email)
    db.add(fwd)
    await db.commit()
    email_service.add_forwarder(body.source_email, body.destination_email)
    return fwd


@router.delete("/forwarders/{fwd_id}")
async def delete_forwarder(fwd_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(EmailForwarder).where(EmailForwarder.id == fwd_id, EmailForwarder.user_id == user.id))
    fwd = result.scalar_one_or_none()
    if not fwd:
        raise HTTPException(status_code=404)
    email_service.remove_forwarder(fwd.source_email)
    await db.delete(fwd)
    await db.commit()
    return {"message": "Forwarder deleted"}


class TestEmailRequest(BaseModel):
    to_email: EmailStr
    from_account: str  # e.g. "admin@test.example.com"


@router.post("/test-send")
async def send_test_email(body: TestEmailRequest, user: User = Depends(get_current_user)):
    """Send a test email via local Postfix to verify mail delivery."""
    import subprocess, shlex
    msg = f"""From: AtlasCP <{body.from_account}>
To: {body.to_email}
Subject: AtlasCP Test Email

This is a test email sent from AtlasCP to verify that your mail server is working correctly.

Sent from: {body.from_account}
Panel: AtlasCP v1.0.0
"""
    try:
        result = subprocess.run(
            ["/usr/sbin/sendmail", "-f", body.from_account, body.to_email],
            input=msg, capture_output=True, text=True, timeout=10,
        )
        if result.returncode == 0:
            return {"message": f"Test email sent to {body.to_email}"}
        return {"message": f"sendmail exited {result.returncode}", "stderr": result.stderr[:200]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

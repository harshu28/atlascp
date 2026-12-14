from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User
from app.models.domain import Domain
from app.models.ftp_account import FTPAccount
from app.core.deps import get_current_user
from app.core.security import get_password_hash
from app.services import ftp_service

router = APIRouter(prefix="/ftp", tags=["FTP"])


class FTPCreate(BaseModel):
    domain_id: int
    ftp_username: str
    password: str
    directory: str = "/"


@router.get("/")
async def list_ftp(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(FTPAccount).where(FTPAccount.user_id == user.id))
    return result.scalars().all()


@router.post("/", status_code=201)
async def create_ftp(body: FTPCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    domain_result = await db.execute(select(Domain).where(Domain.id == body.domain_id, Domain.user_id == user.id))
    domain = domain_result.scalar_one_or_none()
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found")

    full_username = f"{user.username}_{body.ftp_username}"
    directory = domain.document_root if body.directory == "/" else f"{domain.document_root}/{body.directory.lstrip('/')}"

    ftp_service.create_ftp_user(full_username, body.password, directory)
    account = FTPAccount(
        user_id=user.id, domain_id=body.domain_id,
        ftp_username=full_username,
        hashed_password=get_password_hash(body.password),
        directory=directory,
    )
    db.add(account)
    await db.commit()
    return account


@router.delete("/{ftp_id}")
async def delete_ftp(ftp_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(FTPAccount).where(FTPAccount.id == ftp_id, FTPAccount.user_id == user.id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404)
    ftp_service.delete_ftp_user(account.ftp_username)
    await db.delete(account)
    await db.commit()
    return {"message": "FTP account deleted"}

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import secrets

from app.database import get_db
from app.models.user import User
from app.models.database_account import DatabaseAccount
from app.core.deps import get_current_user
from app.core.security import get_password_hash
from app.services import mysql_service

router = APIRouter(prefix="/databases", tags=["Databases"])


class DatabaseCreate(BaseModel):
    db_name: str
    db_user: str
    password: str


@router.get("/")
async def list_databases(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(DatabaseAccount).where(DatabaseAccount.user_id == user.id))
    return result.scalars().all()


@router.post("/", status_code=201)
async def create_database(body: DatabaseCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    prefixed_name = f"{user.username}_{body.db_name}"
    prefixed_user = f"{user.username}_{body.db_user}"

    existing = await db.execute(select(DatabaseAccount).where(DatabaseAccount.db_name == prefixed_name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Database already exists")

    mysql_service.create_database(prefixed_name)
    mysql_service.create_db_user(prefixed_user, body.password)
    mysql_service.grant_privileges(prefixed_user, prefixed_name)

    account = DatabaseAccount(
        user_id=user.id,
        db_name=prefixed_name,
        db_user=prefixed_user,
        hashed_password=get_password_hash(body.password),
    )
    db.add(account)
    await db.commit()
    return account


@router.delete("/{db_id}")
async def delete_database(db_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    result = await db.execute(select(DatabaseAccount).where(DatabaseAccount.id == db_id, DatabaseAccount.user_id == user.id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404)

    mysql_service.delete_database(account.db_name)
    mysql_service.delete_db_user(account.db_user)

    await db.delete(account)
    await db.commit()
    return {"message": "Database deleted"}

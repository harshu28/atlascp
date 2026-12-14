from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import secrets
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.postgres_account import PostgresAccount
from app.core.security import get_password_hash
from app.services import postgres_service

router = APIRouter(prefix="/postgres", tags=["PostgreSQL"])

class PgDBCreate(BaseModel):
    db_name: str
    db_user: str
    password: str

class PgChangePassword(BaseModel):
    new_password: str

@router.get("/")
async def list_dbs(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(PostgresAccount).where(PostgresAccount.user_id == user.id))
    return r.scalars().all()

@router.post("/", status_code=201)
async def create_db(body: PgDBCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    prefixed_db = f"{user.username}_{body.db_name}"
    prefixed_user = f"{user.username}_{body.db_user}"
    postgres_service.create_database(prefixed_db)
    postgres_service.create_user(prefixed_user, body.password)
    postgres_service.grant_privileges(prefixed_user, prefixed_db)
    acc = PostgresAccount(user_id=user.id, db_name=prefixed_db, db_user=prefixed_user,
                          hashed_password=get_password_hash(body.password))
    db.add(acc); await db.commit(); await db.refresh(acc)
    return acc

@router.delete("/{db_id}")
async def delete_db(db_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(PostgresAccount).where(PostgresAccount.id == db_id, PostgresAccount.user_id == user.id))
    acc = r.scalar_one_or_none()
    if not acc: raise HTTPException(404, "DB not found")
    postgres_service.delete_database(acc.db_name)
    postgres_service.delete_user(acc.db_user)
    await db.delete(acc); await db.commit()
    return {"message": "Deleted"}

@router.post("/{db_id}/change-password")
async def change_password(db_id: int, body: PgChangePassword, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(PostgresAccount).where(PostgresAccount.id == db_id, PostgresAccount.user_id == user.id))
    acc = r.scalar_one_or_none()
    if not acc: raise HTTPException(404, "DB not found")
    postgres_service.change_password(acc.db_user, body.new_password)
    acc.hashed_password = get_password_hash(body.new_password)
    await db.commit()
    return {"message": "Password changed"}

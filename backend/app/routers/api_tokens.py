import secrets, hashlib
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.api_token import APIToken

router = APIRouter(prefix="/api-tokens", tags=["API Tokens"])

class TokenCreate(BaseModel):
    name: str
    expires_days: Optional[int] = None

@router.get("/")
async def list_tokens(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(APIToken).where(APIToken.user_id == user.id, APIToken.is_active == True))
    return [{"id": t.id, "name": t.name, "prefix": t.token_prefix, "last_used_at": t.last_used_at,
             "expires_at": t.expires_at, "created_at": t.created_at} for t in r.scalars().all()]

@router.post("/")
async def create_token(body: TokenCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    raw = f"atcp_{secrets.token_urlsafe(32)}"
    hashed = hashlib.sha256(raw.encode()).hexdigest()
    expires = datetime.utcnow() + timedelta(days=body.expires_days) if body.expires_days else None
    t = APIToken(user_id=user.id, name=body.name, token_hash=hashed, token_prefix=raw[:8], expires_at=expires)
    db.add(t); await db.commit(); await db.refresh(t)
    return {"id": t.id, "name": t.name, "token": raw, "note": "Save this — shown only once."}

@router.delete("/{token_id}")
async def revoke(token_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(APIToken).where(APIToken.id == token_id, APIToken.user_id == user.id))
    t = r.scalar_one_or_none()
    if not t: raise HTTPException(404, "Token not found")
    t.is_active = False; await db.commit()
    return {"message": "Token revoked"}

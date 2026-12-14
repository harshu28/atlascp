import pyotp, io, base64
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.two_factor import TwoFactorSecret

router = APIRouter(prefix="/2fa", tags=["Two-Factor Auth"])

class TOTPVerify(BaseModel):
    code: str

@router.get("/status")
async def status(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(TwoFactorSecret).where(TwoFactorSecret.user_id == user.id))
    rec = r.scalar_one_or_none()
    return {"enabled": rec.is_enabled if rec else False}

@router.post("/setup")
async def setup(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(TwoFactorSecret).where(TwoFactorSecret.user_id == user.id))
    rec = r.scalar_one_or_none()
    secret = pyotp.random_base32()
    if rec:
        rec.secret = secret; rec.is_enabled = False
    else:
        rec = TwoFactorSecret(user_id=user.id, secret=secret, is_enabled=False)
        db.add(rec)
    await db.commit()
    uri = pyotp.TOTP(secret).provisioning_uri(user.email, issuer_name="AtlasCP")
    try:
        import qrcode
        qr = qrcode.make(uri)
        buf = io.BytesIO(); qr.save(buf, "PNG")
        qr_b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    except ImportError:
        qr_b64 = None
    return {"secret": secret, "totp_uri": uri, "qr_code": qr_b64}

@router.post("/enable")
async def enable(body: TOTPVerify, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(TwoFactorSecret).where(TwoFactorSecret.user_id == user.id))
    rec = r.scalar_one_or_none()
    if not rec: raise HTTPException(400, "Call /setup first")
    if not pyotp.TOTP(rec.secret).verify(body.code, valid_window=1):
        raise HTTPException(400, "Invalid code")
    rec.is_enabled = True; await db.commit()
    return {"message": "2FA enabled"}

@router.post("/disable")
async def disable(body: TOTPVerify, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    r = await db.execute(select(TwoFactorSecret).where(TwoFactorSecret.user_id == user.id))
    rec = r.scalar_one_or_none()
    if not rec or not rec.is_enabled: raise HTTPException(400, "2FA not enabled")
    if not pyotp.TOTP(rec.secret).verify(body.code, valid_window=1):
        raise HTTPException(400, "Invalid code")
    rec.is_enabled = False; await db.commit()
    return {"message": "2FA disabled"}

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from app.core.deps import get_current_user
from app.models.user import User
from app.services import spamassassin_service

router = APIRouter(prefix="/spam", tags=["Spam Filter"])

class SpamConfig(BaseModel):
    enabled: bool
    score_threshold: Optional[float] = 5.0
    rewrite_subject: Optional[bool] = True
    report_safe: Optional[int] = 1

@router.get("/status")
async def status(_: User = Depends(get_current_user)):
    return spamassassin_service.get_status()

@router.post("/configure")
async def configure(body: SpamConfig, _: User = Depends(get_current_user)):
    if body.enabled:
        spamassassin_service.enable_spamassassin()
        spamassassin_service.configure(body.score_threshold, body.rewrite_subject, body.report_safe)
    else:
        spamassassin_service.disable_spamassassin()
    return {"message": "SpamAssassin configured", "enabled": body.enabled}

@router.post("/test")
async def test_message(email_text: str, _: User = Depends(get_current_user)):
    return spamassassin_service.test_message(email_text)

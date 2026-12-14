from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List, Optional
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services.ai_deploy_service import stream_deployment

router = APIRouter(prefix="/ai-deploy", tags=["AI Deployer"])

class Message(BaseModel):
    role: str
    content: str

class DeployRequest(BaseModel):
    messages: List[Message]

@router.post("/chat")
async def ai_deploy_chat(body: DeployRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    messages = [{"role": m.role, "content": m.content} for m in body.messages]
    return StreamingResponse(
        stream_deployment(messages, user.id, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )

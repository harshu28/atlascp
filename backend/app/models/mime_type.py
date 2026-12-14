from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.sql import func
from app.database import Base

class MimeType(Base):
    __tablename__ = "mime_types"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=False)
    extension = Column(String(32), nullable=False)
    mime_type = Column(String(128), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

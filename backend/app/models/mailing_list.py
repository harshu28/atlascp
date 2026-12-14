from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum
from sqlalchemy.sql import func
import enum
from app.database import Base

class ListPolicy(str, enum.Enum):
    open = "open"
    moderated = "moderated"
    closed = "closed"

class MailingList(Base):
    __tablename__ = "mailing_lists"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=False)
    list_name = Column(String(128), nullable=False)
    list_email = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    policy = Column(Enum(ListPolicy), default=ListPolicy.open)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class MailingListMember(Base):
    __tablename__ = "mailing_list_members"
    id = Column(Integer, primary_key=True, index=True)
    list_id = Column(Integer, ForeignKey("mailing_lists.id"), nullable=False)
    email = Column(String(255), nullable=False)
    is_moderator = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

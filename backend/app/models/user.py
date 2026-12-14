from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    reseller = "reseller"
    user = "user"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(Enum(UserRole), default=UserRole.user, nullable=False)
    reseller_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    is_suspended = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    package = relationship("Package", foreign_keys=[package_id])
    reseller = relationship("User", remote_side=[id], foreign_keys=[reseller_id])
    domains = relationship("Domain", back_populates="owner", cascade="all, delete-orphan")
    email_accounts = relationship("EmailAccount", back_populates="owner", cascade="all, delete-orphan")
    database_accounts = relationship("DatabaseAccount", back_populates="owner", cascade="all, delete-orphan")
    ftp_accounts = relationship("FTPAccount", back_populates="owner", cascade="all, delete-orphan")
    cron_jobs = relationship("CronJob", back_populates="owner", cascade="all, delete-orphan")

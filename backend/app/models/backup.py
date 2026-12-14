from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, BigInteger
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class BackupType(str, enum.Enum):
    full = "full"
    files_only = "files_only"
    db_only = "db_only"


class BackupStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class BackupDestination(str, enum.Enum):
    local = "local"
    s3 = "s3"


class Backup(Base):
    __tablename__ = "backups"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    backup_type = Column(Enum(BackupType), default=BackupType.full)
    destination = Column(Enum(BackupDestination), default=BackupDestination.local)
    file_path = Column(String(512), nullable=True)
    s3_key = Column(String(512), nullable=True)
    file_size_bytes = Column(BigInteger, default=0)
    status = Column(Enum(BackupStatus), default=BackupStatus.pending)
    error_message = Column(String(1024), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

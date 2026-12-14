from sqlalchemy import Column, Integer, BigInteger, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class ResellerLimits(Base):
    __tablename__ = "reseller_limits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)

    max_accounts = Column(Integer, default=10)
    max_domains = Column(Integer, default=20)
    max_disk_mb = Column(BigInteger, default=10240)   # 10 GB
    max_bandwidth_gb = Column(Integer, default=100)
    max_email_accounts = Column(Integer, default=50)
    max_databases = Column(Integer, default=20)
    max_ftp_accounts = Column(Integer, default=20)
    max_subdomains = Column(Integer, default=50)

    allow_overselling = Column(Boolean, default=False)
    allow_shell = Column(Boolean, default=False)
    allow_ssl = Column(Boolean, default=True)
    allow_park_domains = Column(Boolean, default=True)
    allow_addon_domains = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User", foreign_keys=[user_id])

from sqlalchemy import Column, Integer, String, Boolean, DateTime, BigInteger
from sqlalchemy.sql import func

from app.database import Base


class Package(Base):
    __tablename__ = "packages"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), unique=True, nullable=False)
    description = Column(String(512), nullable=True)

    max_domains = Column(Integer, default=1)
    max_subdomains = Column(Integer, default=5)
    max_email_accounts = Column(Integer, default=5)
    max_databases = Column(Integer, default=2)
    max_ftp_accounts = Column(Integer, default=2)
    max_cron_jobs = Column(Integer, default=5)

    disk_quota_mb = Column(BigInteger, default=1024)
    bandwidth_quota_gb = Column(Integer, default=10)

    allow_shell = Column(Boolean, default=False)
    allow_ssl = Column(Boolean, default=True)
    allow_subdomains = Column(Boolean, default=True)
    allow_parked_domains = Column(Boolean, default=False)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

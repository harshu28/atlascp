from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class SSLProvider(str, enum.Enum):
    letsencrypt = "letsencrypt"
    custom = "custom"


class SSLCertificate(Base):
    __tablename__ = "ssl_certificates"

    id = Column(Integer, primary_key=True, index=True)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=False, unique=True)
    provider = Column(Enum(SSLProvider), default=SSLProvider.letsencrypt)
    cert_path = Column(String(512), nullable=True)
    key_path = Column(String(512), nullable=True)
    chain_path = Column(String(512), nullable=True)
    issued_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    auto_renew = Column(Boolean, default=True)
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    domain = relationship("Domain", back_populates="ssl_certificate")

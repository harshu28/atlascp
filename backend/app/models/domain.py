from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class PHPVersion(str, enum.Enum):
    php74 = "7.4"
    php80 = "8.0"
    php81 = "8.1"
    php82 = "8.2"
    php83 = "8.3"


class Domain(Base):
    __tablename__ = "domains"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    domain_name = Column(String(255), unique=True, index=True, nullable=False)
    document_root = Column(String(512), nullable=False)
    php_version = Column(Enum(PHPVersion), default=PHPVersion.php82)
    is_active = Column(Boolean, default=True)
    is_suspended = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="domains")
    subdomains = relationship("SubDomain", back_populates="domain", cascade="all, delete-orphan")
    ssl_certificate = relationship("SSLCertificate", back_populates="domain", uselist=False, cascade="all, delete-orphan")
    email_accounts = relationship("EmailAccount", back_populates="domain", cascade="all, delete-orphan")
    ftp_accounts = relationship("FTPAccount", back_populates="domain", cascade="all, delete-orphan")
    dns_records = relationship("DNSRecord", back_populates="domain", cascade="all, delete-orphan")


class SubDomain(Base):
    __tablename__ = "subdomains"

    id = Column(Integer, primary_key=True, index=True)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=False)
    subdomain = Column(String(64), nullable=False)
    document_root = Column(String(512), nullable=False)
    php_version = Column(Enum(PHPVersion), default=PHPVersion.php82)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    domain = relationship("Domain", back_populates="subdomains")

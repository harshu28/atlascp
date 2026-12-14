from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class AppType(str, enum.Enum):
    wordpress = "wordpress"
    joomla = "joomla"
    drupal = "drupal"
    laravel = "laravel"
    static = "static"


class AppInstall(Base):
    __tablename__ = "app_installs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=False)
    app_type = Column(Enum(AppType), nullable=False)
    install_path = Column(String(512), nullable=False)
    db_name = Column(String(64), nullable=True)
    db_user = Column(String(64), nullable=True)
    app_url = Column(String(255), nullable=True)
    version = Column(String(32), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    domain = relationship("Domain")

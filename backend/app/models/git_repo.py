from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from app.database import Base

class GitRepo(Base):
    __tablename__ = "git_repos"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=False)
    repo_path = Column(String(512), nullable=False)
    deploy_path = Column(String(512), nullable=False)
    branch = Column(String(128), default="main")
    remote_url = Column(String(512), nullable=True)
    is_active = Column(Boolean, default=True)
    last_deploy_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

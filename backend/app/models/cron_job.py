from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class CronJob(Base):
    __tablename__ = "cron_jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    command = Column(Text, nullable=False)
    minute = Column(String(16), default="0")
    hour = Column(String(16), default="0")
    day_of_month = Column(String(16), default="*")
    month = Column(String(16), default="*")
    day_of_week = Column(String(16), default="*")
    comment = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="cron_jobs")

    @property
    def schedule(self):
        return f"{self.minute} {self.hour} {self.day_of_month} {self.month} {self.day_of_week}"

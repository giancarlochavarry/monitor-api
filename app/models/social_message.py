from typing import Optional
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class SocialMessageRecord(Base):
    __tablename__ = "social_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    platform = Column(String(30), nullable=False, index=True)  # whatsapp, facebook, messenger, instagram, telegram
    contact_name = Column(String(200), nullable=True)
    sender = Column(String(200), nullable=True)
    text = Column(Text, nullable=False)
    is_group = Column(Boolean, default=False)
    message_timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    raw_data = Column(Text, nullable=True)  # JSON payload
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)

    device = relationship("Device", back_populates="social_messages")

from typing import Optional
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, Integer, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class WhatsAppChat(Base):
    __tablename__ = "whatsapp_chats"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id: Mapped[str] = mapped_column(String, ForeignKey("devices.id"), nullable=False)
    contact_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    contact_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    is_business: Mapped[bool] = mapped_column(Boolean, default=False)  # WhatsApp Business
    last_message_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    device = relationship("Device", back_populates="whatsapp_chats")
    messages = relationship("WhatsAppMessage", back_populates="chat", cascade="all, delete-orphan",
                            order_by="WhatsAppMessage.recorded_at")


class WhatsAppMessage(Base):
    __tablename__ = "whatsapp_messages"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    chat_id: Mapped[str] = mapped_column(String, ForeignKey("whatsapp_chats.id"), nullable=False)
    sender: Mapped[str] = mapped_column(String(50), nullable=False)  # "me" or the contact name/number
    message_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    message_type: Mapped[str] = mapped_column(String(20), default="text")  # text, image, audio, video, etc
    source: Mapped[str] = mapped_column(String(20), default="notification")  # notification, ocr, screenshot
    screenshot_id: Mapped[Optional[str]] = mapped_column(String, ForeignKey("screenshots.id"), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    chat = relationship("WhatsAppChat", back_populates="messages")

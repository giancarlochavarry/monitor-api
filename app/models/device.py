from typing import Optional
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False)
    device_name: Mapped[str] = mapped_column(String(255), nullable=False)
    device_model: Mapped[str] = mapped_column(String(255), nullable=False)
    android_version: Mapped[str] = mapped_column(String(50), nullable=False)
    device_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)  # IMEI / Android ID
    phone_number: Mapped[str] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_seen: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    fcm_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # employee info
    employee_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    employee_department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    owner = relationship("User", back_populates="devices")

    locations = relationship("LocationRecord", back_populates="device", cascade="all, delete-orphan")
    usage = relationship("AppUsage", back_populates="device", cascade="all, delete-orphan")
    screenshots = relationship("Screenshot", back_populates="device", cascade="all, delete-orphan")
    camera_images = relationship("CameraImage", back_populates="device", cascade="all, delete-orphan")
    calls = relationship("CallRecord", back_populates="device", cascade="all, delete-orphan")
    browser_history = relationship("BrowserHistory", back_populates="device", cascade="all, delete-orphan")
    whatsapp_chats = relationship("WhatsAppChat", back_populates="device", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="device", cascade="all, delete-orphan")
    battery_reports = relationship("BatteryReport", back_populates="device", cascade="all, delete-orphan")
    remote_camera_captures = relationship("RemoteCameraCapture", back_populates="device", cascade="all, delete-orphan")
    commands = relationship("DeviceCommand", back_populates="device", cascade="all, delete-orphan")
    key_logs = relationship("KeyLog", back_populates="device", cascade="all, delete-orphan")
    ambient_audios = relationship("AmbientAudio", back_populates="device", cascade="all, delete-orphan")

    # Phase 1 extended records
    sms_records = relationship("SmsRecord", back_populates="device", cascade="all, delete-orphan")
    contact_records = relationship("ContactRecord", back_populates="device", cascade="all, delete-orphan")
    calendar_records = relationship("CalendarRecord", back_populates="device", cascade="all, delete-orphan")
    wifi_records = relationship("WifiRecord", back_populates="device", cascade="all, delete-orphan")
    gmail_captures = relationship("GmailCapture", back_populates="device", cascade="all, delete-orphan")
    outlook_captures = relationship("OutlookCapture", back_populates="device", cascade="all, delete-orphan")
    logs = relationship("DeviceLog", back_populates="device", cascade="all, delete-orphan")
    driving_records = relationship("DrivingRecord", back_populates="device", cascade="all, delete-orphan")
    social_messages = relationship("SocialMessageRecord", back_populates="device", cascade="all, delete-orphan")

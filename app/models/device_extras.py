from typing import Optional
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class BatteryReport(Base):
    __tablename__ = "battery_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id: Mapped[str] = mapped_column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    level: Mapped[int] = mapped_column(Integer, nullable=False)  # 0-100
    is_charging: Mapped[bool] = mapped_column(default=False)
    temperature: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # Celsius
    voltage: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # mV
    technology: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # Li-ion, etc.
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    device = relationship("Device", back_populates="battery_reports")


class RemoteCameraCapture(Base):
    __tablename__ = "remote_camera_captures"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id: Mapped[str] = mapped_column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    camera_type: Mapped[str] = mapped_column(String(20), nullable=False)  # "front" or "back"
    image_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    captured_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # "pending", "captured", "failed"

    device = relationship("Device", back_populates="remote_camera_captures")


class DeviceCommand(Base):
    __tablename__ = "device_commands"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id: Mapped[str] = mapped_column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    command: Mapped[str] = mapped_column(String(50), nullable=False)  # "take_photo_front", "take_photo_back", "request_battery", "sync_all"
    params: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON params
    status: Mapped[str] = mapped_column(String(20), default="pending")  # "pending", "sent", "completed", "failed"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    device = relationship("Device", back_populates="commands")


class KeyLog(Base):
    __tablename__ = "key_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id: Mapped[str] = mapped_column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    app_package: Mapped[str] = mapped_column(String(255), nullable=True)  # com.whatsapp, etc.
    app_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)  # texto capturado
    event_type: Mapped[str] = mapped_column(String(50), default="text_changed")  # text_changed, focused, clicked
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    device = relationship("Device", back_populates="key_logs")


class AmbientAudio(Base):
    __tablename__ = "ambient_audios"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    device_id: Mapped[str] = mapped_column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    audio_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # path to the audio file
    duration_seconds: Mapped[int] = mapped_column(Integer, default=10)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    device = relationship("Device", back_populates="ambient_audios")

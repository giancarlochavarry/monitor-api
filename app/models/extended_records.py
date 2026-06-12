from typing import Optional, List
from datetime import datetime
from sqlalchemy import Column, String, Integer, BigInteger, Boolean, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class SmsRecord(Base):
    __tablename__ = "sms_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    sms_id = Column(BigInteger, nullable=False)
    address = Column(String(20), nullable=False)
    contact_name = Column(String(100), nullable=True)
    body = Column(Text, nullable=False)
    type = Column(Integer, nullable=False)  # 1=inbox, 2=sent
    date = Column(DateTime, nullable=False)
    is_mms = Column(Boolean, default=False)
    mms_subject = Column(String(255), nullable=True)
    read = Column(Boolean, default=True)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)

    device = relationship("Device", back_populates="sms_records")


class ContactRecord(Base):
    __tablename__ = "contact_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    name = Column(String(200), nullable=True)
    phone = Column(String(20), nullable=False)
    phone_type = Column(Integer, nullable=True)
    email = Column(String(200), nullable=True)
    photo_url = Column(Text, nullable=True)
    times_contacted = Column(Integer, default=0)
    last_time_contacted = Column(DateTime, nullable=True)
    starred = Column(Boolean, default=False)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)

    device = relationship("Device", back_populates="contact_records")


class CalendarRecord(Base):
    __tablename__ = "calendar_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    event_id = Column(BigInteger, nullable=False)
    title = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    event_location = Column(String(500), nullable=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    all_day = Column(Boolean, default=False)
    organizer = Column(String(200), nullable=True)
    calendar_name = Column(String(200), nullable=True)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)

    device = relationship("Device", back_populates="calendar_records")


class WifiRecord(Base):
    __tablename__ = "wifi_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    ssid = Column(String(100), nullable=False)
    bssid = Column(String(20), nullable=True)
    capabilities = Column(String(200), nullable=True)
    frequency = Column(Integer, nullable=True)
    rssi = Column(Integer, nullable=True)
    is_connected = Column(Boolean, default=False)
    ip_address = Column(String(45), nullable=True)
    link_speed = Column(Integer, nullable=True)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)

    device = relationship("Device", back_populates="wifi_records")


class GmailCapture(Base):
    __tablename__ = "gmail_captures"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    sender = Column(String(200), nullable=True)
    sender_email = Column(String(200), nullable=True)
    recipient = Column(String(200), nullable=True)
    subject = Column(String(500), nullable=True)
    body = Column(Text, nullable=True)
    timestamp = Column(DateTime, nullable=False)
    is_read = Column(Boolean, default=False)
    labels = Column(String(500), nullable=True)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)

    device = relationship("Device", back_populates="gmail_captures")


class OutlookCapture(Base):
    __tablename__ = "outlook_captures"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    sender = Column(String(200), nullable=True)
    sender_email = Column(String(200), nullable=True)
    recipient = Column(String(200), nullable=True)
    subject = Column(String(500), nullable=True)
    body = Column(Text, nullable=True)
    timestamp = Column(DateTime, nullable=False)
    is_read = Column(Boolean, default=False)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)

    device = relationship("Device", back_populates="outlook_captures")


class DeviceLog(Base):
    __tablename__ = "device_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    log_type = Column(String(50), nullable=False, index=True)
    data_json = Column(Text, nullable=False)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)

    device = relationship("Device", back_populates="logs")


class DrivingRecord(Base):
    __tablename__ = "driving_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(36), ForeignKey("devices.id"), nullable=False, index=True)
    driving_id = Column(String(100), nullable=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)
    start_latitude = Column(Float, nullable=True)
    start_longitude = Column(Float, nullable=True)
    end_latitude = Column(Float, nullable=True)
    end_longitude = Column(Float, nullable=True)
    max_speed = Column(Float, nullable=True)
    avg_speed = Column(Float, nullable=True)
    distance_meters = Column(Float, nullable=True)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False)

    device = relationship("Device", back_populates="driving_records")

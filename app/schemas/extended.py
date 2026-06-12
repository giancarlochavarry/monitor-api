from typing import Optional
from datetime import datetime
from pydantic import BaseModel


# ─── SMS ──────────────────────────────────────────────
class SmsCreate(BaseModel):
    sms_id: int
    address: str
    contact_name: Optional[str] = None
    body: str
    type: int
    date: datetime
    is_mms: bool = False
    mms_subject: Optional[str] = None
    read: bool = True

class SmsResponse(SmsCreate):
    id: int
    device_id: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


# ─── Contacts ─────────────────────────────────────────
class ContactCreate(BaseModel):
    name: Optional[str] = None
    phone: str
    phone_type: Optional[int] = None
    email: Optional[str] = None
    photo_url: Optional[str] = None
    times_contacted: int = 0
    last_time_contacted: Optional[datetime] = None
    starred: bool = False

class ContactResponse(ContactCreate):
    id: int
    device_id: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


# ─── Calendar ─────────────────────────────────────────
class CalendarCreate(BaseModel):
    event_id: int
    title: Optional[str] = None
    description: Optional[str] = None
    event_location: Optional[str] = None
    start_time: datetime
    end_time: datetime
    all_day: bool = False
    organizer: Optional[str] = None
    calendar_name: Optional[str] = None

class CalendarResponse(CalendarCreate):
    id: int
    device_id: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


# ─── WiFi ─────────────────────────────────────────────
class WifiCreate(BaseModel):
    ssid: str
    bssid: Optional[str] = None
    capabilities: Optional[str] = None
    frequency: Optional[int] = None
    rssi: Optional[int] = None
    is_connected: bool = False
    ip_address: Optional[str] = None
    link_speed: Optional[int] = None

class WifiResponse(WifiCreate):
    id: int
    device_id: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


# ─── Gmail ────────────────────────────────────────────
class GmailCreate(BaseModel):
    sender: Optional[str] = None
    sender_email: Optional[str] = None
    recipient: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    timestamp: datetime
    is_read: bool = False

class GmailResponse(GmailCreate):
    id: int
    device_id: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


# ─── Outlook ──────────────────────────────────────────
class OutlookCreate(BaseModel):
    sender: Optional[str] = None
    sender_email: Optional[str] = None
    recipient: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    timestamp: datetime
    is_read: bool = False

class OutlookResponse(OutlookCreate):
    id: int
    device_id: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


# ─── Device Log ───────────────────────────────────────
class DeviceLogCreate(BaseModel):
    log_type: str
    data_json: str

class DeviceLogResponse(DeviceLogCreate):
    id: int
    device_id: str
    recorded_at: datetime

    model_config = {"from_attributes": True}

from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class WhatsAppMessageCreate(BaseModel):
    chat_id: Optional[str] = None
    sender: str  # "me" or contact name/number
    message_text: Optional[str] = None
    message_type: str = "text"
    source: str = "notification"  # notification, ocr, screenshot
    screenshot_id: Optional[str] = None
    is_read: bool = False
    recorded_at: datetime


class WhatsAppMessageResponse(BaseModel):
    id: str
    chat_id: str
    sender: str
    message_text: Optional[str]
    message_type: str
    source: str
    screenshot_id: Optional[str]
    is_read: bool
    recorded_at: datetime

    model_config = {"from_attributes": True}


class WhatsAppChatResponse(BaseModel):
    id: str
    device_id: str
    contact_name: Optional[str]
    contact_number: Optional[str]
    is_business: bool
    last_message_at: Optional[datetime]
    created_at: datetime
    message_count: int = 0

    model_config = {"from_attributes": True}


class WhatsAppChatDetail(WhatsAppChatResponse):
    messages: list[WhatsAppMessageResponse] = []


class WhatsAppOcrCreate(BaseModel):
    """Create a WhatsApp chat entry from OCR data"""
    contact_name: Optional[str] = None
    contact_number: Optional[str] = None
    is_business: bool = False
    messages: list[WhatsAppMessageCreate]

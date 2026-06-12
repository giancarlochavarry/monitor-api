from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel


class SocialMessageCreate(BaseModel):
    platform: str
    sender: str
    text: str
    is_group: bool = False
    timestamp: Optional[datetime] = None
    contact_name: Optional[str] = None

class SocialBatchCreate(BaseModel):
    platform: str
    contact_name: Optional[str] = None
    messages: List[SocialMessageCreate]

    model_config = {"from_attributes": True}

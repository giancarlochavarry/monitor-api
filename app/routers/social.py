from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime
import json

from app.database import get_db
from app.models.device import Device
from app.models.social_message import SocialMessageRecord
from app.schemas.social import SocialBatchCreate
from app.models.user import User
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/devices/{device_id}/social", tags=["Social"])


async def _get_device(device_id: str, current_user: User, db: AsyncSession) -> Device:
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Dispositivo no encontrado")
    if not current_user.is_admin and device.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    return device


@router.post("/batch", status_code=201)
async def record_social_batch(
    device_id: str,
    data: dict = Body(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Receive batch social messages from device log."""
    device = await _get_device(device_id, current_user, db)
    
    platform = data.get("platform", "unknown")
    contact_name = data.get("contact_name")
    messages = data.get("messages", [])
    
    if not messages:
        return {"status": "ok", "count": 0}

    records = []
    for msg in messages:
        record = SocialMessageRecord(
            device_id=device.id,
            platform=platform,
            contact_name=contact_name or msg.get("sender"),
            sender=msg.get("sender"),
            text=msg.get("text", ""),
            is_group=msg.get("is_group", False),
            message_timestamp=datetime.fromtimestamp(
                msg.get("timestamp", datetime.now().timestamp())
            ) if msg.get("timestamp") else datetime.now(),
            raw_data=json.dumps(msg)
        )
        records.append(record)
    
    db.add_all(records)
    device.last_seen = datetime.now()
    await db.commit()
    
    return {"status": "ok", "count": len(records)}


@router.get("/messages")
async def get_social_messages(
    device_id: str,
    platform: Optional[str] = Query(None),
    contact: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    
    query = select(SocialMessageRecord).where(
        SocialMessageRecord.device_id == device_id
    ).order_by(desc(SocialMessageRecord.message_timestamp))
    
    if platform:
        query = query.where(SocialMessageRecord.platform == platform)
    if contact:
        query = query.where(SocialMessageRecord.contact_name.ilike(f"%{contact}%"))
    
    result = await db.execute(query.limit(limit))
    messages = result.scalars().all()
    
    return [
        {
            "id": m.id,
            "platform": m.platform,
            "contact_name": m.contact_name,
            "sender": m.sender,
            "text": m.text,
            "is_group": m.is_group,
            "timestamp": m.message_timestamp.isoformat(),
            "recorded_at": m.recorded_at.isoformat(),
        }
        for m in messages
    ]


@router.get("/platforms")
async def get_social_platforms(
    device_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get list of platforms with messages for this device."""
    await _get_device(device_id, current_user, db)
    
    result = await db.execute(
        select(SocialMessageRecord.platform)
        .where(SocialMessageRecord.device_id == device_id)
        .distinct()
    )
    platforms = [row[0] for row in result.all()]
    
    return {"platforms": platforms}


@router.get("/contacts")
async def get_social_contacts(
    device_id: str,
    platform: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get list of unique contacts from social messages."""
    await _get_device(device_id, current_user, db)
    
    query = select(SocialMessageRecord.contact_name).where(
        SocialMessageRecord.device_id == device_id,
        SocialMessageRecord.contact_name.isnot(None)
    ).distinct()
    
    if platform:
        query = query.where(SocialMessageRecord.platform == platform)
    
    result = await db.execute(query)
    contacts = [row[0] for row in result.all() if row[0]]
    
    return {"contacts": contacts}

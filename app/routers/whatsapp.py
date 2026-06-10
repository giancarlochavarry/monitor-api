from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from datetime import datetime, timezone

from app.database import get_db
from app.models.device import Device
from app.models.whatsapp_chat import WhatsAppChat, WhatsAppMessage
from app.models.user import User
from app.schemas.whatsapp import (
    WhatsAppChatResponse, WhatsAppChatDetail,
    WhatsAppMessageResponse, WhatsAppMessageCreate,
    WhatsAppOcrCreate,
)
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/devices/{device_id}/whatsapp", tags=["WhatsApp"])


async def _get_device(device_id: str, current_user: User, db: AsyncSession) -> Device:
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Dispositivo no encontrado")
    if not current_user.is_admin and device.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    return device


@router.get("/chats", response_model=list[WhatsAppChatResponse])
async def list_chats(
    device_id: str,
    is_business: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)

    query = (
        select(
            WhatsAppChat,
            func.count(WhatsAppMessage.id).label("message_count"),
        )
        .outerjoin(WhatsAppMessage, WhatsAppMessage.chat_id == WhatsAppChat.id)
        .where(WhatsAppChat.device_id == device_id)
        .group_by(WhatsAppChat.id)
        .order_by(desc(WhatsAppChat.last_message_at))
    )

    if is_business is not None:
        query = query.where(WhatsAppChat.is_business == is_business)
    if search:
        query = query.where(
            WhatsAppChat.contact_name.ilike(f"%{search}%")
            | WhatsAppChat.contact_number.ilike(f"%{search}%")
        )

    result = await db.execute(query)
    rows = result.all()
    return [
        WhatsAppChatResponse(
            **{c: getattr(chat, c) for c in WhatsAppChat.__table__.columns.keys()},
            message_count=count,
        )
        for chat, count in rows
    ]


@router.get("/chats/{chat_id}", response_model=WhatsAppChatDetail)
async def get_chat(
    device_id: str,
    chat_id: str,
    limit: int = Query(100, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)

    result = await db.execute(
        select(WhatsAppChat).where(WhatsAppChat.id == chat_id, WhatsAppChat.device_id == device_id)
    )
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat no encontrado")

    # get total message count
    count_result = await db.execute(
        select(func.count(WhatsAppMessage.id)).where(WhatsAppMessage.chat_id == chat_id)
    )
    total_msgs = count_result.scalar() or 0

    msg_result = await db.execute(
        select(WhatsAppMessage)
        .where(WhatsAppMessage.chat_id == chat_id)
        .order_by(desc(WhatsAppMessage.recorded_at))
        .limit(limit)
    )
    messages = msg_result.scalars().all()

    return WhatsAppChatDetail(
        **{c: getattr(chat, c) for c in WhatsAppChat.__table__.columns.keys()},
        message_count=total_msgs,
        messages=list(reversed(messages)),  # oldest first
    )


@router.post("/ocr", status_code=201)
async def ingest_ocr_data(
    device_id: str,
    data: WhatsAppOcrCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Endpoint to ingest WhatsApp chat data extracted via OCR + screenshots.
    The Android app sends the chat contact + messages parsed from the screenshot.
    """
    device = await _get_device(device_id, current_user, db)

    # find existing chat or create new
    result = await db.execute(
        select(WhatsAppChat).where(
            WhatsAppChat.device_id == device.id,
            WhatsAppChat.contact_number == data.contact_number,
        )
    )
    chat = result.scalar_one_or_none()

    if not chat:
        chat = WhatsAppChat(
            device_id=device.id,
            contact_name=data.contact_name,
            contact_number=data.contact_number,
            is_business=data.is_business,
        )
        db.add(chat)
        await db.flush()

    # add messages
    for msg in data.messages:
        message = WhatsAppMessage(
            chat_id=chat.id,
            sender=msg.sender,
            message_text=msg.message_text,
            message_type=msg.message_type,
            source=msg.source,
            screenshot_id=msg.screenshot_id,
            is_read=msg.is_read,
            recorded_at=msg.recorded_at,
        )
        db.add(message)

    # update chat metadata
    chat.last_message_at = data.messages[-1].recorded_at if data.messages else None
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()

    return {"status": "ok", "chat_id": chat.id, "messages_added": len(data.messages)}

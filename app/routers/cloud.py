import asyncio
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.device import Device
from app.models.user import User
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/cloud", tags=["Cloud"])

UPLOAD_DIR = Path(__file__).parent.parent / "static" / "cloud"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Active WebSocket connections for real-time commands
active_connections: dict[str, WebSocket] = {}


# ─── STS Token (temporary credentials for OSS-style upload) ───

@router.post("/sts")
async def get_sts_token():
    """Generate temporary STS token for cloud upload (simplified OSS-compatible)."""
    # In production, this would request from Alibaba Cloud STS service
    # For now, generates local temporary credentials
    token = {
        "access_key_id": f"AKID{uuid.uuid4().hex[:8]}",
        "access_key_secret": uuid.uuid4().hex,
        "security_token": uuid.uuid4().hex,
        "bucket": "monitor-uploads",
        "endpoint": "https://monitor-uploads.s3.amazonaws.com",
        "expiration": datetime.now(timezone.utc).isoformat()
    }
    return token


# ─── File Upload Proxy (replaces direct OSS SDK on device) ───

@router.post("/upload")
async def proxy_upload(
    device_id: str = Form(...),
    remote_path: str = Form(...),
    content_type: str = Form(...),
    access_key_id: str = Form(...),
    access_key_secret: str = Form(...),
    security_token: str = Form(...),
    file: UploadFile = File(...),
):
    """Receive uploaded files from devices and store locally (OSS proxy)."""
    # Store locally (in production, forward to OSS/S3)
    dest_dir = UPLOAD_DIR / device_id / Path(remote_path).parent
    dest_dir.mkdir(parents=True, exist_ok=True)

    filename = Path(remote_path).name
    dest_path = dest_dir / filename

    content = await file.read()
    dest_path.write_bytes(content)

    return {
        "status": "ok",
        "url": f"/static/cloud/{device_id}/{remote_path}",
        "size": len(content),
        "content_type": content_type
    }


@router.get("/files/{device_id}")
async def list_device_files(device_id: str):
    """List uploaded files for a device."""
    device_dir = UPLOAD_DIR / device_id
    if not device_dir.exists():
        return {"files": []}

    files = []
    for path in device_dir.rglob("*"):
        if path.is_file():
            files.append({
                "path": str(path.relative_to(UPLOAD_DIR)),
                "size": path.stat().st_size,
                "modified": datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()
            })

    return {"device_id": device_id, "files": files}


# ─── FCM Send (server → device push notification) ──────────

class FcmMessage(BaseModel):
    title: Optional[str] = "Monitor"
    body: Optional[str] = None
    action: str
    payload: Optional[dict] = {}
    priority: Optional[str] = "high"


@router.post("/fcm/send/{device_id}")
async def send_fcm(
    device_id: str,
    message: FcmMessage,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send FCM push notification to a device."""
    # Get device's FCM token
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    if not device.fcm_token:
        raise HTTPException(status_code=400, detail="Device has no FCM token")

    # Build FCM message
    fcm_data = {
        "action": message.action,
        "payload": json.dumps(message.payload),
        "priority": message.priority,
    }

    # In production: use firebase-admin to send
    # from firebase_admin import messaging
    # msg = messaging.Message(
    #     data=fcm_data,
    #     token=device.fcm_token,
    #     android=messaging.AndroidConfig(priority=message.priority)
    # )
    # response = messaging.send(msg)

    return {
        "status": "queued",
        "device_id": device_id,
        "action": message.action,
        "fcm_token": device.fcm_token[:20] + "...",
        "note": "FCM send simulated — install firebase-admin for real push"
    }


@router.post("/fcm/broadcast")
async def broadcast_fcm(
    message: FcmMessage,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send FCM to all devices (broadcast)."""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only")

    result = await db.execute(
        select(Device).where(Device.fcm_token.isnot(None))
    )
    devices = result.scalars().all()

    sent_count = 0
    for device in devices:
        sent_count += 1

    return {
        "status": "broadcast_queued",
        "device_count": sent_count,
        "action": message.action,
    }


# ─── WebSocket for real-time command relay ───────────────

@router.websocket("/ws/client/{device_id}")
async def device_websocket(websocket: WebSocket, device_id: str):
    """Device-side WebSocket for real-time bidirectional communication."""
    await websocket.accept()
    active_connections[device_id] = websocket

    try:
        # Send auth challenge
        await websocket.send_text(json.dumps({
            "type": "auth_challenge"
        }))

        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            msg_type = msg.get("type", "")

            if msg_type == "auth":
                # Auth with device_id
                await websocket.send_text(json.dumps({
                    "type": "auth_ok",
                    "device_id": device_id
                }))
            elif msg_type == "pong":
                # Keep alive
                pass
            elif msg_type == "location":
                # Relay to dashboard (in production: store & broadcast)
                pass
            elif msg_type == "event":
                # Device event
                pass

    except WebSocketDisconnect:
        active_connections.pop(device_id, None)


@router.get("/ws/status")
async def get_ws_status():
    """Get active WebSocket connections."""
    return {
        "active_devices": list(active_connections.keys()),
        "count": len(active_connections)
    }

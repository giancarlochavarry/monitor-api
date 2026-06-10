from typing import Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
import aiofiles
import os
import uuid

from app.database import get_db
from app.models.device import Device
from app.models.device_extras import BatteryReport, RemoteCameraCapture, DeviceCommand, KeyLog, AmbientAudio
from app.models.user import User
from app.schemas.device_extras import (
    BatteryReportCreate, BatteryReportResponse,
    RemoteCameraCaptureCreate, RemoteCameraCaptureResponse, RemoteCameraUpload,
    DeviceCommandCreate, DeviceCommandResponse, DeviceCommandCheck,
    KeyLogCreate, KeyLogResponse,
    AmbientAudioCreate, AmbientAudioResponse,
)
from app.utils.deps import get_current_user, get_current_user_optional

router = APIRouter(prefix="/api/devices/{device_id}", tags=["Device Extras"])


# ─── Helper ────────────────────────────────────
async def _get_device(device_id: str, current_user, db):
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Dispositivo no encontrado")
    return device


# ─── Battery ────────────────────────────────────
@router.post("/battery", response_model=BatteryReportResponse)
async def report_battery(
    device_id: str,
    req: BatteryReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    device = await _get_device(device_id, current_user, db)
    report = BatteryReport(
        device_id=device.id,
        level=req.level,
        is_charging=req.is_charging,
        temperature=req.temperature,
        voltage=req.voltage,
        technology=req.technology,
    )
    db.add(report)
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(report)
    return report


@router.get("/battery", response_model=list[BatteryReportResponse])
async def get_battery_history(
    device_id: str,
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    result = await db.execute(
        select(BatteryReport)
        .where(BatteryReport.device_id == device_id)
        .order_by(desc(BatteryReport.recorded_at))
        .limit(limit)
    )
    return result.scalars().all()


# ─── Remote Camera ──────────────────────────────
@router.post("/camera-remote/request", response_model=RemoteCameraCaptureResponse)
async def request_camera_capture(
    device_id: str,
    req: RemoteCameraCaptureCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    capture = RemoteCameraCapture(
        device_id=device_id,
        camera_type=req.camera_type,
        status="pending",
    )
    db.add(capture)
    await db.commit()
    await db.refresh(capture)
    return capture


@router.post("/camera-remote/upload", response_model=RemoteCameraCaptureResponse)
async def upload_camera_capture(
    device_id: str,
    req: RemoteCameraUpload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    result = await db.execute(
        select(RemoteCameraCapture).where(
            RemoteCameraCapture.id == req.capture_id,
            RemoteCameraCapture.device_id == device_id,
        )
    )
    capture = result.scalar_one_or_none()
    if not capture:
        raise HTTPException(status_code=404, detail="Captura no encontrada")
    capture.image_url = req.image_url
    capture.captured_at = req.captured_at
    capture.status = "captured"
    await db.commit()
    await db.refresh(capture)
    return capture


@router.get("/camera-remote", response_model=list[RemoteCameraCaptureResponse])
async def get_remote_camera_captures(
    device_id: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    result = await db.execute(
        select(RemoteCameraCapture)
        .where(RemoteCameraCapture.device_id == device_id)
        .order_by(desc(RemoteCameraCapture.requested_at))
        .limit(limit)
    )
    return result.scalars().all()


# ─── Commands ───────────────────────────────────
@router.post("/commands", response_model=DeviceCommandResponse)
async def send_command(
    device_id: str,
    req: DeviceCommandCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    cmd = DeviceCommand(
        device_id=device_id,
        command=req.command,
        params=req.params,
    )
    db.add(cmd)
    await db.commit()
    await db.refresh(cmd)
    return cmd


@router.get("/commands/pending", response_model=DeviceCommandCheck)
async def check_pending_commands(
    device_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """APK polls this to check if there are pending commands"""
    result = await db.execute(
        select(DeviceCommand)
        .where(DeviceCommand.device_id == device_id, DeviceCommand.status == "pending")
        .order_by(DeviceCommand.created_at.asc())
        .limit(1)
    )
    cmd = result.scalar_one_or_none()
    if not cmd:
        return DeviceCommandCheck()

    cmd.status = "sent"
    await db.commit()

    # Check if it's a camera or audio command
    capture_id = None
    if cmd.command in ("take_photo_front", "take_photo_back"):
        # Create a capture request
        camera_type = "front" if "front" in cmd.command else "back"
        capture = RemoteCameraCapture(
            device_id=device_id,
            camera_type=camera_type,
            status="pending",
        )
        db.add(capture)
        await db.commit()
        await db.refresh(capture)
        capture_id = capture.id
    elif cmd.command == "record_ambient":
        # Create a placeholder capture_id so APK can track it
        capture_id = str(uuid.uuid4())

    return DeviceCommandCheck(
        command=cmd.command,
        params=cmd.params,
        capture_id=capture_id,
    )


@router.post("/commands/{command_id}/complete")
async def complete_command(
    device_id: str,
    command_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    result = await db.execute(
        select(DeviceCommand).where(
            DeviceCommand.id == command_id,
            DeviceCommand.device_id == device_id,
        )
    )
    cmd = result.scalar_one_or_none()
    if not cmd:
        raise HTTPException(status_code=404, detail="Comando no encontrado")
    cmd.status = "completed"
    cmd.completed_at = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "ok"}


@router.get("/commands", response_model=list[DeviceCommandResponse])
async def get_command_history(
    device_id: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    result = await db.execute(
        select(DeviceCommand)
        .where(DeviceCommand.device_id == device_id)
        .order_by(desc(DeviceCommand.created_at))
        .limit(limit)
    )
    return result.scalars().all()


# ─── KeyLog ───────────────────────────────────────
@router.post("/keylogs", response_model=KeyLogResponse)
async def report_keylog(
    device_id: str,
    req: KeyLogCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    await _get_device(device_id, current_user, db)
    log = KeyLog(
        device_id=device_id,
        app_package=req.app_package,
        app_name=req.app_name,
        text=req.text,
        event_type=req.event_type,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return log


@router.get("/keylogs", response_model=list[KeyLogResponse])
async def get_keylogs(
    device_id: str,
    limit: int = 50,
    app: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_device(device_id, current_user, db)
    query = select(KeyLog).where(KeyLog.device_id == device_id)
    if app:
        query = query.where(KeyLog.app_package == app)
    query = query.order_by(desc(KeyLog.recorded_at)).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


# ─── Ambient Audio ─────────────────────────────────
AUDIO_UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "audio")
os.makedirs(AUDIO_UPLOAD_DIR, exist_ok=True)

CAMERA_UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "camera")
os.makedirs(CAMERA_UPLOAD_DIR, exist_ok=True)


@router.post("/camera-upload")
async def upload_camera_image(
    device_id: str,
    image: UploadFile = File(...),
    camera_type: str = "back",
    captured_at: Optional[str] = None,
    capture_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """APK uploads a real camera JPEG via multipart/form-data"""
    from app.models.camera_image import CameraImage
    from datetime import datetime, timezone

    device = await _get_device(device_id, current_user, db)

    filename = f"cam_{uuid.uuid4()}.jpg"
    filepath = os.path.join(CAMERA_UPLOAD_DIR, filename)
    async with aiofiles.open(filepath, "wb") as f:
        await f.write(await image.read())

    image_url = f"/static/camera/{filename}"
    ts = datetime.fromisoformat(captured_at) if captured_at else datetime.now(timezone.utc)

    cam = CameraImage(
        device_id=device.id,
        image_url=image_url,
        camera_type=camera_type,
        captured_at=ts,
    )
    db.add(cam)

    # If this was triggered by a remote command, mark the capture as done
    if capture_id:
        result = await db.execute(
            select(RemoteCameraCapture).where(
                RemoteCameraCapture.id == capture_id,
                RemoteCameraCapture.device_id == device_id,
            )
        )
        remote = result.scalar_one_or_none()
        if remote:
            remote.image_url = image_url
            remote.captured_at = ts
            remote.status = "captured"

    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(cam)
    return {"id": cam.id, "image_url": image_url, "camera_type": camera_type, "captured_at": ts.isoformat()}


@router.post("/audio-ambient", response_model=AmbientAudioResponse)
async def upload_ambient_audio(
    device_id: str,
    audio: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    """APK uploads ambient audio recording via multipart/form-data"""
    device = await _get_device(device_id, current_user, db)

    # Save the audio file
    file_ext = os.path.splitext(audio.filename or "audio.mp4")[1] or ".mp4"
    filename = f"ambient_{uuid.uuid4()}{file_ext}"
    filepath = os.path.join(AUDIO_UPLOAD_DIR, filename)

    async with aiofiles.open(filepath, "wb") as f:
        content = await audio.read()
        await f.write(content)

    audio_url = f"/static/audio/{filename}"

    record = AmbientAudio(
        device_id=device.id,
        audio_url=audio_url,
        duration_seconds=10,
    )
    db.add(record)
    device.last_seen = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(record)
    return record


@router.get("/audio-ambient", response_model=list[AmbientAudioResponse])
async def get_ambient_audios(
    device_id: str,
    limit: int = Query(default=5, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List ambient audio recordings for a device"""
    await _get_device(device_id, current_user, db)
    result = await db.execute(
        select(AmbientAudio)
        .where(AmbientAudio.device_id == device_id)
        .order_by(desc(AmbientAudio.recorded_at))
        .limit(limit)
    )
    return result.scalars().all()

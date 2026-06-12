from fastapi import APIRouter, UploadFile, File, Form, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime, timezone
import os, uuid, json
from pathlib import Path

from app.database import get_db
from app.models.device import Device
from app.models.user import User
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api", tags=["Streaming & AI"])

UPLOAD_DIR = Path(__file__).parent.parent / "static" / "streams"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DASHCAM_DIR = Path(__file__).parent.parent / "static" / "dashcam"
DASHCAM_DIR.mkdir(parents=True, exist_ok=True)

# Active WebSocket connections for streaming
active_streams: dict[str, WebSocket] = {}
active_dashcams: dict[str, WebSocket] = {}


# ─── Live Stream Upload ───────────────────────────────

@router.post("/stream/upload")
async def upload_stream_segment(
    session_id: str = Form(...),
    device_id: str = Form(...),
    segment: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Receive video segments from live streaming."""
    seg_dir = UPLOAD_DIR / device_id / session_id
    seg_dir.mkdir(parents=True, exist_ok=True)

    seg_path = seg_dir / f"seg_{len(list(seg_dir.iterdir()))}.mp4"
    content = await segment.read()
    seg_path.write_bytes(content)

    return {"status": "ok", "path": str(seg_path), "size": len(content)}


@router.get("/stream/{device_id}/segments")
async def get_stream_segments(device_id: str):
    """List available stream segments for a device."""
    device_dir = UPLOAD_DIR / device_id
    if not device_dir.exists():
        return {"segments": []}

    all_segments = []
    for session_dir in sorted(device_dir.iterdir()):
        segs = sorted(session_dir.iterdir())
        all_segments.append({
            "session_id": session_dir.name,
            "segment_count": len(segs),
            "segments": [s.name for s in segs]
        })

    return {"device_id": device_id, "sessions": all_segments}


# ─── DashCam Upload ───────────────────────────────────

@router.post("/dashcam/upload")
async def upload_dashcam(
    device_id: str = Form(...),
    speed_kmh: str = Form(...),
    timestamp: str = Form(...),
    video: UploadFile = File(...),
):
    """Receive DashCam recording."""
    cam_dir = DASHCAM_DIR / device_id
    cam_dir.mkdir(parents=True, exist_ok=True)

    filename = f"dashcam_{uuid.uuid4().hex[:8]}.mp4"
    filepath = cam_dir / filename
    content = await video.read()
    filepath.write_bytes(content)

    return {
        "status": "ok",
        "filename": filename,
        "size": len(content),
        "speed_kmh": speed_kmh
    }


@router.get("/dashcam/{device_id}")
async def get_dashcam_recordings(device_id: str):
    """List DashCam recordings for a device."""
    cam_dir = DASHCAM_DIR / device_id
    if not cam_dir.exists():
        return {"recordings": []}

    recordings = []
    for f in sorted(cam_dir.iterdir(), reverse=True):
        recordings.append({
            "filename": f.name,
            "size": f.stat().st_size,
            "created": datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc).isoformat()
        })

    return {"device_id": device_id, "recordings": recordings}


# ─── WebSocket for live streaming commands ────────────

@router.websocket("/ws/stream/{device_id}")
async def stream_websocket(websocket: WebSocket, device_id: str):
    await websocket.accept()
    active_streams[device_id] = websocket

    try:
        while True:
            data = await websocket.receive_text()
            # Commands from dashboard to device
            cmd = json.loads(data)
            action = cmd.get("action", "")

            # Here we would forward to device via FCM
            # For now, just echo back
            await websocket.send_text(json.dumps({
                "status": "received",
                "action": action,
                "device_id": device_id
            }))
    except WebSocketDisconnect:
        active_streams.pop(device_id, None)


@router.get("/stream/active")
async def get_active_streams():
    """List currently streaming devices."""
    return {
        "active_streams": list(active_streams.keys()),
        "active_dashcams": list(active_dashcams.keys())
    }

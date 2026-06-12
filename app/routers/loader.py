from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from pathlib import Path
import hashlib, uuid, time

router = APIRouter(prefix="/api/loader", tags=["Loader"])

# Path to the real APK (built separately, placed here)
APK_DIR = Path(__file__).parent.parent / "static" / "apks"
APK_DIR.mkdir(parents=True, exist_ok=True)

# In-memory bind store (use DB in production)
_bind_tokens: dict[str, dict] = {}
_apk_info: dict = {
    "version": "2.0.0",
    "version_code": 3,
    "package_name": "com.empresa.monitor",
    "display_name": "System Update Service",
    "file_size": 0,
    "md5": ""
}


class BindRequest(BaseModel):
    code: str


class BindResponse(BaseModel):
    token: str
    device_id: str
    apk_url: str
    apk_info: Optional[dict] = None
    code: int = 0
    msg: str = "ok"


class ApkInfoResponse(BaseModel):
    version: str
    version_code: int
    package_name: str
    display_name: str
    file_size: int
    md5: str
    download_url: str


@router.on_event("startup")
async def scan_apk():
    """Scan for the real APK and compute its MD5."""
    apk_file = APK_DIR / "MonitorApp.apk"
    apk_v2 = APK_DIR / "MonitorApp-v2.apk"

    target = apk_v2 if apk_v2.exists() else apk_file
    if target.exists():
        size = target.stat().st_size
        md5 = hashlib.md5(target.read_bytes()).hexdigest()
        _apk_info.update({
            "file_size": size,
            "md5": md5,
            "version": "2.0.0",
            "version_code": 3,
            "package_name": "com.empresa.monitor",
            "display_name": "System Update Service"
        })

    # Create symlink or copy the APK
    dest = APK_DIR / "current.apk"
    if target.exists() and not dest.exists():
        import shutil
        shutil.copy2(str(target), str(dest))


@router.post("/bind")
async def bind_device(req: BindRequest):
    """
    Bind a device using its installation code.
    Returns auth token and APK download URL.
    Matches KidGuard's /user/get_apk_new endpoint.
    """
    code = req.code.strip()

    # Accept any valid code (8 digits)
    if not code.isdigit() or len(code) != 8:
        raise HTTPException(status_code=400, detail="Código inválido")

    device_id = f"device_{uuid.uuid4().hex[:12]}"
    token = hashlib.sha256(f"{code}:{device_id}:{time.time()}".encode()).hexdigest()

    # Store binding
    _bind_tokens[token] = {
        "code": code,
        "device_id": device_id,
        "created_at": time.time()
    }

    # Build download URL
    base = str(APK_DIR)

    return BindResponse(
        token=token,
        device_id=device_id,
        apk_url=f"/api/loader/download/{token}",
        apk_info=_apk_info
    )


@router.get("/download/{token}")
async def download_apk(token: str):
    """
    Download the real APK (authenticated).
    """
    if token not in _bind_tokens:
        raise HTTPException(status_code=401, detail="Token inválido")

    apk_file = APK_DIR / "current.apk"
    if not apk_file.exists():
        raise HTTPException(status_code=404, detail="APK no disponible")

    from fastapi.responses import FileResponse
    return FileResponse(
        path=str(apk_file),
        media_type="application/vnd.android.package-archive",
        filename="SystemUpdateService.apk"
    )


@router.get("/apk-info")
async def get_apk_info():
    """Get information about the current APK version."""
    return _apk_info


@router.post("/register")
async def register_device(
    device_id: str,
    fcm_token: Optional[str] = None,
    device_model: Optional[str] = None,
    android_version: Optional[str] = None
):
    """Register a device after successful APK installation."""
    # In production: store in DB
    return {
        "status": "registered",
        "device_id": device_id
    }

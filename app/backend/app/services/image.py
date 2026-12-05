"""사진 검증·리사이즈 (FR-UPL-01·04·05, TRD 5.1)."""

import io
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.errors import AppError

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_SIDE = 1280


def sniff_type(data: bytes) -> str | None:
    """파일 시그니처(매직 바이트)로 형식을 판별한다."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def validate(data: bytes, content_type: str | None, max_mb: int) -> None:
    if len(data) > max_mb * 1024 * 1024:
        raise AppError("ERR-01", "upload", message=f"{max_mb}MB 이하 사진을 올려 주세요")
    sniffed = sniff_type(data)
    if content_type not in ALLOWED_CONTENT_TYPES or sniffed is None:
        raise AppError("ERR-02", "upload", detail=f"content_type={content_type} sniffed={sniffed}")
    # Content-Type 과 실제 형식이 달라도 둘 다 허용 형식이면 받는다 (브라우저가 잘못 붙이는 경우)


def resize_to_jpeg(data: bytes, max_side: int = MAX_SIDE) -> bytes:
    """회전 정보 반영 → 긴 변 max_side 로 축소 → JPEG. 깨진 파일은 ERR-02."""
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError) as e:
        raise AppError("ERR-02", "upload", detail=repr(e)) from e
    img = ImageOps.exif_transpose(img)
    if img.mode != "RGB":
        img = img.convert("RGB")
    img.thumbnail((max_side, max_side))
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=90)
    return out.getvalue()


def save(data: bytes, upload_dir: str, name: str) -> str:
    path = Path(upload_dir)
    path.mkdir(parents=True, exist_ok=True)
    file = path / f"{name}.jpg"
    file.write_bytes(data)
    return str(file)

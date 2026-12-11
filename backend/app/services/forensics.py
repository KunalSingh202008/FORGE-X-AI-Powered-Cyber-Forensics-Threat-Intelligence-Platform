import hashlib
import mimetypes
import os
import re
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._-]+")
CHUNK_SIZE = 1024 * 1024


def sanitize_filename(filename: str | None) -> str:
    clean = SAFE_FILENAME.sub("_", Path(filename or "evidence.bin").name).strip("._")
    return clean[:180] or "evidence.bin"


async def preserve_upload(upload: UploadFile, destination: Path, max_bytes: int) -> tuple[str, int]:
    """Stream a user upload to a new immutable-original path without executing it."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".partial")
    digest = hashlib.sha256()
    size = 0
    try:
        with temporary.open("xb") as handle:
            while chunk := await upload.read(CHUNK_SIZE):
                size += len(chunk)
                if size > max_bytes:
                    raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Evidence exceeds the configured size limit.")
                digest.update(chunk)
                handle.write(chunk)
        os.replace(temporary, destination)
        return digest.hexdigest(), size
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def static_metadata(path: Path, original_name: str) -> dict[str, object]:
    with path.open("rb") as handle:
        header = handle.read(4096)
    signature = "unknown"
    if header.startswith(b"MZ"):
        signature = "PE/COFF executable"
    elif header.startswith(b"\x7fELF"):
        signature = "ELF executable"
    elif header.startswith(b"PK\x03\x04"):
        signature = "ZIP archive"
    elif header.startswith(b"%PDF-"):
        signature = "PDF document"
    indicators: list[str] = []
    if signature in {"PE/COFF executable", "ELF executable"}:
        indicators.append("Executable signature identified; file was not executed.")
    if b"powershell" in header.lower() or b"cmd.exe" in header.lower():
        indicators.append("Command interpreter string appears in the first 4 KiB.")
    return {
        "file_extension": Path(original_name).suffix.lower(),
        "detected_mime": mimetypes.guess_type(original_name)[0] or "application/octet-stream",
        "signature": signature,
        "static_indicators": indicators,
        "analysis_limitations": "Static header inspection only; this is not a malware determination.",
    }

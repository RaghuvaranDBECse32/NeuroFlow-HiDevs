"""Multimodal text extraction (Task 4). OCR/audio need optional packages and are never faked."""
import csv
import io
from pathlib import Path

MAX_BYTES = 5_000_000
TEXT = {".txt", ".md"}


class UnsupportedFormat(ValueError):
    pass


def _csv_text(raw: bytes) -> str:
    rows = csv.reader(io.StringIO(raw.decode("utf-8")))
    return "\n".join(", ".join(c.lstrip("=+-@") if c[:1] in "=+-@" else c for c in row) for row in rows)


def _pdf(raw: bytes) -> str:
    from pypdf import PdfReader
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages)


def _docx(raw: bytes) -> str:
    from docx import Document
    return "\n".join(p.text for p in Document(io.BytesIO(raw)).paragraphs)


def _image(raw: bytes) -> str:
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("OCR requires pytesseract, Pillow and the tesseract binary") from exc
    return pytesseract.image_to_string(Image.open(io.BytesIO(raw)))


def _audio(raw: bytes) -> str:
    raise RuntimeError("audio transcription requires a configured speech-to-text provider (e.g. Whisper)")


EXTRACTORS = {".csv": _csv_text, ".pdf": _pdf, ".docx": _docx, ".png": _image, ".jpg": _image,
              ".jpeg": _image, ".mp3": _audio, ".wav": _audio}


def extract_text(filename: str, raw: bytes) -> str:
    if len(raw) > MAX_BYTES:
        raise ValueError("file too large")
    suffix = Path(filename).suffix.lower()
    if suffix in TEXT:
        text = raw.decode("utf-8")
    elif suffix in EXTRACTORS:
        text = EXTRACTORS[suffix](raw)
    else:
        raise UnsupportedFormat(f"unsupported format: {suffix or 'none'}")
    if not text.strip():
        raise ValueError("no extractable text")
    return text

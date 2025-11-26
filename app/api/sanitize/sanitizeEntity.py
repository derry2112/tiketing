import asyncio
import csv
import io
import os
import re
import unicodedata

import magic
from fastapi import HTTPException, UploadFile
from oletools.olevba import VBA_Parser
from PIL import Image

DISALLOWED_EXTENSIONS = {".sh", ".exe", ".bat", ".js"}

ALLOWED_MIME_TYPES = {
    ".png": ["image/png"],
    ".jpg": ["image/jpeg"],
    ".jpeg": ["image/jpeg"],
    ".pdf": ["application/pdf"],
    ".doc": ["application/msword"],
    ".docx": [
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    ],
    ".xls": ["application/vnd.ms-excel"],
    ".xlsx": [
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel",
    ],
    ".csv": ["text/csv", "text/plain"],
}

MAX_FILE_SIZE = 10 * 1024 * 1024

SUSPICIOUS_PDF_KEYWORDS = [
    "/JavaScript",
    "/JS",
    "/AA",
    "/OpenAction",
    "/EmbeddedFile",
    "/Launch",
    "/URI",
    "AcroForm",
    "RichMedia",
]

SUSPICIOUS_PATTERNS = [
    r"<\?php",
    r"<script.*?>",
    r"eval\(",
    r"base64_decode\(",
    r"shell_exec\(",
    r"system\(",
    r"echo\s",
    r"iframe",
    r"onerror\s*=",
    r"onload\s*=",
    r"vbscript:",
    r"javascript:",
]


def sanitize_filename(filename: str) -> str:
    filename = os.path.basename(filename)
    filename = (
        unicodedata.normalize("NFKD", filename)
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    filename = re.sub(r"[^\w\s-]", "", filename).strip().lower()
    return re.sub(r"[-\s]+", "-", filename)


def scan_office_file_for_macros(file_bytes: bytes, filename: str):
    vba = VBA_Parser(filename=filename, data=file_bytes)
    if vba.detect_vba_macros():
        macro_info = vba.analyze_macros()
        suspicious = [k for (_, _, k, _) in macro_info if k]
        if suspicious:
            raise HTTPException(
                400,
                f"File {filename} mengandung macro mencurigakan: "
                f"{', '.join(suspicious)}",
            )


def scan_csv_for_injection(file_bytes: bytes, filename: str):
    text = file_bytes.decode("utf-8", errors="ignore")
    for row in csv.reader(io.StringIO(text)):
        for cell in row:
            if cell.strip().startswith(("=", "+", "-", "@")):
                raise HTTPException(
                    400,
                    f"File {filename} mengandung kemungkinan formula "
                    f"injection di cell: '{cell.strip()}'",
                )


async def scan_pdf_for_malicious_content(file: UploadFile):
    content = await file.read(MAX_FILE_SIZE)
    text = content.decode("latin-1", errors="ignore")
    if any(keyword in text for keyword in SUSPICIOUS_PDF_KEYWORDS):
        raise HTTPException(400, "File PDF mengandung konten mencurigakan.")
    file.file.seek(0)


async def scan_image_for_scripts(file: UploadFile):
    try:
        Image.open(file.file).verify()
    except Exception:
        raise HTTPException(400, "File bukan image valid atau rusak.")
    await scan_file_for_scripts(file)


async def scan_file_for_scripts(file: UploadFile):
    content = await file.read(MAX_FILE_SIZE)
    text = content.decode("utf-8", errors="ignore")
    if any(re.search(pattern, text, re.IGNORECASE) for pattern in SUSPICIOUS_PATTERNS):
        raise HTTPException(400, "File mengandung konten mencurigakan.")
    file.file.seek(0)


async def detect_mime_async(file: UploadFile) -> str:
    file.file.seek(0)
    buffer = await asyncio.to_thread(file.file.read, 2048)
    file.file.seek(0)
    return await asyncio.to_thread(magic.from_buffer, buffer, mime=True)


async def validate_uploaded_file(file: UploadFile) -> str:
    filename = file.filename.lower()
    ext = os.path.splitext(filename)[-1]

    if ext in DISALLOWED_EXTENSIONS:
        raise HTTPException(400, f"File {filename} tidak diperbolehkan.")

    if ext not in ALLOWED_MIME_TYPES:
        raise HTTPException(400, f"Format file {filename} tidak diizinkan.")

    file.file.seek(0, os.SEEK_END)
    if file.file.tell() > MAX_FILE_SIZE:
        raise HTTPException(400, f"Ukuran file {filename} terlalu besar.")
    file.file.seek(0)

    mime = await detect_mime_async(file)
    if mime == "application/x-dosexec" or mime not in ALLOWED_MIME_TYPES[ext]:
        raise HTTPException(
            400, f"Tipe file {filename} tidak diizinkan (mime: {mime})."
        )

    file.file.seek(0)
    if ext in [".doc", ".docx", ".xls", ".xlsx"]:
        scan_office_file_for_macros(await file.read(), filename)
    elif ext == ".csv":
        scan_csv_for_injection(await file.read(), filename)
    elif ext == ".pdf":
        await scan_pdf_for_malicious_content(file)
    elif ext in [".png", ".jpg", ".jpeg"]:
        await scan_image_for_scripts(file)
    else:
        await scan_file_for_scripts(file)

    return mime

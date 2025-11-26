import asyncio
import csv
import io
import os
import re
import unicodedata
import uuid
from datetime import date, datetime
from typing import List

import magic
from fastapi import HTTPException, UploadFile
from oletools.olevba import VBA_Parser
from PIL import Image
from PyPDF2 import PdfReader

from app.core.config import S3_BUCKET_NAME, s3_client
from app.core.logging import logger
from app.model.ticketsModel.ticketModel import Ticket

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
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
SUSPICIOUS_PDF_KEYWORDS = [
    "/JavaScript",
    "/JS",
    # "/AA",
    # "/OpenAction",
    # "/EmbeddedFile",
    "/Launch",
    # "/URI",
    # "AcroForm",
    "RichMedia",
]
SUSPICIOUS_PATTERNS = [
    r"<\?php",
    r"<script.*?>",
    r"eval\(",
    r"base64_decode\(",
    r"shell_exec\(",
    r"system\(",
    r"echo\\s",
    r"iframe",
    r"onerror\\s*=",
    r"onload\\s*=",
    r"vbscript:",
    r"javascript:",
]


def get_mime_type(filename: str) -> str:
    mime_map = {
        ".xlsx": (
            "application/vnd.openxmlformats-officedocument." "spreadsheetml.sheet"
        ),
        ".xls": "application/vnd.ms-excel",
        ".csv": "text/csv",
        ".pdf": "application/pdf",
        ".doc": "application/msword",
        ".docx": (
            "application/vnd.openxmlformats-officedocument." "wordprocessingml.document"
        ),
        ".ppt": "application/vnd.ms-powerpoint",
        ".pptx": (
            "application/vnd.openxmlformats-officedocument."
            "presentationml.presentation"
        ),
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
    }

    ext = os.path.splitext(filename)[1].lower()
    return mime_map.get(ext, "application/octet-stream")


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
                f"File {filename} mengandung makro"
                f"mencurigakan: {', '.join(suspicious)}",
            )


# def scan_csv_for_injection(file_bytes: bytes, filename: str):
#     text = file_bytes.decode("utf-8", errors="ignore")
#     for row in csv.reader(io.StringIO(text)):
#         for cell in row:
#             if cell.strip().startswith(("=", "+", "-", "@")):
#                 raise HTTPException(
#                     400,
#                     f"File {filename} mengandung kemungkinan "
#                     f"injeksi formula: '{cell.strip()}'",
#                 )


def scan_csv_for_injection(file_bytes: bytes, filename: str):
    text = file_bytes.decode("utf-8", errors="ignore")
    try:
        reader = csv.reader(
            io.StringIO(text, newline=""),
            delimiter=",",
            quoting=csv.QUOTE_MINIMAL,
            skipinitialspace=True,
        )
        for row in reader:
            for cell in row:
                if cell.strip().startswith(("=", "+", "-", "@")):
                    raise HTTPException(
                        400,
                        f"File {filename} mengandung kemungkinan "
                        f"injeksi formula: '{cell.strip()}'",
                    )
    except csv.Error as e:
        raise HTTPException(
            400,
            f"File {filename} tidak valid sebagai CSV: {str(e)}",
        )


async def scan_pdf_for_malicious_content(file: UploadFile):
    try:
        content = await file.read(MAX_FILE_SIZE)
        pdf_stream = io.BytesIO(content)
        reader = PdfReader(pdf_stream)

        for page in reader.pages:
            if "/AA" in page or "/OpenAction" in page:
                raise HTTPException(400, "File PDF mengandung action mencurigakan.")

            annots = page.get("/Annots")
            if annots:
                for annot in annots:
                    obj = annot.get_object()
                    if "/A" in obj:
                        action = obj["/A"]
                        if any(key in action for key in SUSPICIOUS_PDF_KEYWORDS):
                            raise HTTPException(
                                400, "File PDF mengandung konten mencurigakan."
                            )

        file.file.seek(0)

    except Exception:
        file.file.seek(0)
        raw = await file.read(MAX_FILE_SIZE)
        if any(
            k in raw.decode("latin-1", errors="ignore") for k in SUSPICIOUS_PDF_KEYWORDS
        ):
            raise HTTPException(400, "File PDF mengandung konten mencurigakan.")
        file.file.seek(0)


async def scan_image_for_scripts(file: UploadFile):
    try:
        Image.open(file.file).verify()
    except Exception as exc:
        raise HTTPException(400, "File bukan gambar valid atau rusak.") from exc
    await scan_file_for_scripts(file)


async def scan_file_for_scripts(file: UploadFile):
    content = await file.read(MAX_FILE_SIZE)
    text = content.decode("utf-8", errors="ignore")
    if any(re.search(pattern, text, re.IGNORECASE) for pattern in SUSPICIOUS_PATTERNS):
        raise HTTPException(400, "File mengandung konten mencurigakan.")
    file.file.seek(0)


async def detect_mime_async(file) -> str:
    file.file.seek(0)
    buffer = await asyncio.to_thread(file.file.read, 2048)
    file.file.seek(0)
    return await asyncio.to_thread(magic.from_buffer, buffer, mime=True)


async def validate_uploaded_file(file: UploadFile) -> str:
    filename = file.filename.lower()
    ext = os.path.splitext(filename)[-1]

    if ext in DISALLOWED_EXTENSIONS:
        raise HTTPException(400, f"File {filename} tidak diizinkan.")

    if ext not in ALLOWED_MIME_TYPES:
        raise HTTPException(400, f"Format file {filename} tidak diizinkan.")

    file.file.seek(0, os.SEEK_END)
    if file.file.tell() > MAX_FILE_SIZE:
        raise HTTPException(
            400, f"Ukuran file {filename} terlalu besar (maksimum 10MB)."
        )
    file.file.seek(0)

    mime = await detect_mime_async(file)
    if mime == "application/x-dosexec" or mime not in ALLOWED_MIME_TYPES[ext]:
        raise HTTPException(
            400, f"Tipe file {filename} tidak diizinkan (mime: {mime})."
        )

    file.file.seek(0)
    if ext in [".doc", ".docx", ".xls", ".xlsx"]:
        scan_office_file_for_macros(await file.read(), filename)
        file.file.seek(0)
    elif ext == ".csv":
        scan_csv_for_injection(await file.read(), filename)
        file.file.seek(0)
    elif ext == ".pdf":
        await scan_pdf_for_malicious_content(file)
        file.file.seek(0)
    elif ext in [".png", ".jpg", ".jpeg"]:
        await scan_image_for_scripts(file)
        file.file.seek(0)
    else:
        await scan_file_for_scripts(file)
        file.file.seek(0)

    return mime


async def upload_file_to_s3_async(file: UploadFile, file_key: str):
    file.file.seek(0)
    await asyncio.to_thread(
        s3_client.upload_fileobj,
        file.file,
        S3_BUCKET_NAME,
        file_key,
    )
    return file_key


def generate_ticket_code(today: date, count: int) -> str:
    return f"SIM-{today.strftime('%Y%m%d')}{count + 1:03d}"


async def generate_ticket_number():
    today = date.today()
    while True:
        count = await Ticket.filter(created_at__startswith=today).count()
        ticket_number = generate_ticket_code(today, count)
        if not await Ticket.filter(number_ticket=ticket_number).exists():
            return ticket_number


def generate_filename(original_name: str) -> str:
    ext = os.path.splitext(original_name)[-1].lower()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = str(uuid.uuid4())
    return f"{timestamp}_{unique_id}{ext}"


async def upload_files_to_s3(files: List[UploadFile]) -> List[str]:
    file_keys = []
    for file in files:
        try:
            await validate_uploaded_file(file)

            filename_only = generate_filename(file.filename)

            file_key = f"tickets/attachments/{filename_only}"

            await upload_file_to_s3_async(file, file_key)

            # simpan ke DB hanya nama file unik
            file_keys.append(filename_only)

        except Exception as e:
            logger.error("Failed to upload file %s: %s", file.filename, str(e))
            raise

    return file_keys

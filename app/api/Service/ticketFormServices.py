import mimetypes
import os
from datetime import date, datetime
from io import BytesIO
from typing import List, Optional

from fastapi import UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from tortoise.exceptions import IntegrityError
from tortoise.transactions import in_transaction

from app.api.activity.activityRouter import UserActivityLog
from app.core.config import S3_BUCKET_NAME, s3_client
from app.core.logging import logger
from app.model.masterModel.kategoriModel import KategoriTiket
from app.model.masterModel.priorityModel import PriorityStatus
from app.model.ticketsModel.ticketModel import Ticket, TicketAttachment
from app.utils.fileValidate import (
    generate_ticket_number,
    get_mime_type,
    upload_files_to_s3,
)

today = date.today()
now = datetime.now().time()
ATTACHMENT_FOLDER = "tickets/attachments/"


async def create_ticket_service(
    title: str,
    name: str,
    email: str,
    email_pelapor: str,
    contact_number: str,
    description: str,
    location: str,
    ticket_status_id: int,
    priority_id: int,
    flag_del: bool,
    file: Optional[List[UploadFile]] = None,
):
    try:
        async with in_transaction():
            ticket_number = await generate_ticket_number()
            logger.info("Creating Ticket with number: %s", ticket_number)

            priority = await PriorityStatus.get(id=priority_id)
            status = await KategoriTiket.get(id=ticket_status_id)

            ticket = await Ticket.create(
                title=title,
                email=email,
                number_ticket=ticket_number,
                name=name,
                email_pelapor=email_pelapor,
                contact_number=contact_number,
                description=description,
                location=location,
                ticket_status=status,
                priority=priority,
                flag_del=flag_del,
            )

            urls = []
            attachments = []
            if file:
                urls = await upload_files_to_s3(file)
            for key in urls:
                attachment = await TicketAttachment.create(ticket=ticket, file_url=key)
                attachments.append(
                    {"id": attachment.id, "file_url": attachment.file_url}
                )
            await UserActivityLog.create(
                user_email=email,
                action="create_ticket",
                description=f"Created ticket #{ticket_number}",
                ticket=ticket,
            )

            response_data = {
                "id": ticket.id,
                "number_ticket": ticket.number_ticket,
                "title": ticket.title,
                "name": ticket.name,
                "email": ticket.email,
                "email_pelapor": ticket.email_pelapor,
                "contact_number": ticket.contact_number,
                "description": ticket.description,
                "location": ticket.location,
                "priority_id": ticket.priority_id,
                "ticket_status_id": ticket.ticket_status_id,
                "flag_del": ticket.flag_del,
                "created_at": (
                    ticket.created_at.isoformat() if ticket.created_at else None
                ),
                "attachments": attachments,
                # "attachments": [{"file_url": url} for url in urls],
            }

        return JSONResponse(
            status_code=200,
            content={
                "message": f"Ticket #{ticket_number} created successfully",
                "data": response_data,
            },
        )

    except IntegrityError as e:
        logger.error("Integrity error creating ticket: %s", str(e))
        return JSONResponse(
            status_code=400,
            content={"message": "Integrity error creating ticket"},
        )
    except Exception as e:
        logger.error("Unexpected error creating ticket: %s", str(e))
        return JSONResponse(
            status_code=500,
            content={"message": "Unexpected error creating ticket"},
        )


async def download_attachment_service(attachments_id: int):
    attachment = await TicketAttachment.get_or_none(id=attachments_id).prefetch_related(
        "ticket"
    )
    if not attachment:
        return JSONResponse(
            status_code=404,
            content={"status": "failed", "message": "Attachment not found"},
        )

    try:
        s3_key = f"{ATTACHMENT_FOLDER}{attachment.file_url}"
        s3_response = s3_client.get_object(Bucket=S3_BUCKET_NAME, Key=s3_key)

        file_content = s3_response["Body"].read()
        file_stream = BytesIO(file_content)

        file_name = os.path.basename(attachment.file_url)
        mime_type = get_mime_type(file_name)

        logger.info(
            f"Download {file_name} ({mime_type}),"
            f" size={s3_response['ContentLength']} bytes"
        )

    except Exception as e:
        logger.error(f"Failed to fetch {attachment.file_url} from S3: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "failed",
                "message": f"Failed to fetch from S3: {str(e)}",
            },
        )

    return StreamingResponse(
        file_stream,
        media_type=mime_type,
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


async def view_attachment_service(attachment_id: int):
    attachment = await TicketAttachment.get_or_none(id=attachment_id)
    if not attachment:
        return JSONResponse(
            status_code=404,
            content={"status": "failed", "message": "Attachment not found"},
        )

    try:
        s3_key = f"{ATTACHMENT_FOLDER}{attachment.file_url}"
        s3_response = s3_client.get_object(Bucket=S3_BUCKET_NAME, Key=s3_key)
        file_stream = s3_response["Body"]
    except Exception as e:
        logger.error(f"Failed to fetch {attachment.file_url} from S3: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"status": "failed", "message": f"Failed to fetch file: {str(e)}"},
        )

    ext = os.path.splitext(attachment.file_url)[1].lower()
    media_type, _ = mimetypes.guess_type(f"file{ext}")
    if not media_type:
        media_type = "application/octet-stream"

    headers = {"Content": f'inline; filename="{os.path.basename(attachment.file_url)}"'}

    return StreamingResponse(file_stream, media_type=media_type, headers=headers)

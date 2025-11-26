from fastapi.responses import JSONResponse
from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError

from app.core.logging import logger
from app.model.ticketsModel.ticketModel import Ticket
from app.pydantic.attachment.attachmentPydantic import (
    TicketAttachment,
    TicketAttachmentResponse,
)


async def get_ticket_attachments_service(
    ticket_id: int,
) -> JSONResponse:
    try:
        logger.info(
            "Fetching attachments for ticket_id=%s",
            ticket_id,
        )

        ticket = await Ticket.get(id=ticket_id).prefetch_related("attachments")

        if not ticket.attachments:
            logger.warning(
                "No attachments found for ticket_id=%s",
                ticket_id,
            )
            return JSONResponse(
                status_code=404,
                content=TicketAttachmentResponse(
                    status="error",
                    message="No attachments found",
                    data=[],
                ).model_dump(),
            )

        attachments = [
            TicketAttachment(
                id=att.id,
                file_url=att.file_url,
            )
            for att in ticket.attachments
        ]

        logger.info(
            "Found %s attachments for ticket_id=%s",
            len(attachments),
            ticket_id,
        )

        return JSONResponse(
            status_code=200,
            content=TicketAttachmentResponse(
                status="success",
                message="Attachments retrieved successfully",
                data=attachments,
            ).model_dump(),
        )

    except DoesNotExist:
        logger.error("Ticket %s not found", ticket_id)
        return JSONResponse(
            status_code=404,
            content=TicketAttachmentResponse(
                status="error",
                message=f"Ticket {ticket_id} not found",
                data=[],
            ).model_dump(),
        )

    except IntegrityError as e:
        logger.error(
            "Integrity error ticket_id=%s: %s",
            ticket_id,
            str(e),
        )
        return JSONResponse(
            status_code=400,
            content=TicketAttachmentResponse(
                status="error",
                message="Database integrity error",
                data=[],
            ).model_dump(),
        )

    except OperationalError as e:
        logger.error(
            "Operational error ticket_id=%s: %s",
            ticket_id,
            str(e),
        )
        return JSONResponse(
            status_code=500,
            content=TicketAttachmentResponse(
                status="error",
                message="Database operational error",
                data=[],
            ).model_dump(),
        )

    except Exception:
        logger.exception(
            "Unexpected error fetching attachments for ticket_id=%s",
            ticket_id,
        )
        return JSONResponse(
            status_code=500,
            content=TicketAttachmentResponse(
                status="error",
                message="Internal server error",
                data=[],
            ).model_dump(),
        )

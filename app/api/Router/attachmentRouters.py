from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.attachmentServices import get_ticket_attachments_service
from app.pydantic.attachment.attachmentPydantic import TicketAttachmentResponse

router_attachment = APIRouter(
    prefix="/attachment", tags=["Attachment"], dependencies=[Depends(get_current_user)]
)


@router_attachment.get("/{ticket_id}", response_model=TicketAttachmentResponse)
async def get_attachment_endpoint(ticket_id: int):
    return await get_ticket_attachments_service(ticket_id)

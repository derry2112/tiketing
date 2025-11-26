from typing import Any, List, Optional

from fastapi import APIRouter, Depends, File, UploadFile

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.dashboardServices import check_user_rating_complete
from app.api.Service.ticketFormServices import (
    create_ticket_service,
    download_attachment_service,
)
from app.pydantic.ticket.ticketPydantic import TicketCreateRequest, TicketResponse

router_ticket = APIRouter(
    prefix="/tickets", tags=["Tickets"], dependencies=[Depends(get_current_user)]
)

# user_info = {"email": "derry.tri@bpkpenaburjakarta.or.id"}


@router_ticket.post("/create-ticket", response_model=TicketResponse)
async def create_ticket_endpoint(
    form_data: TicketCreateRequest = Depends(),
    file: Optional[List[UploadFile]] = File(None),
    user_info: dict = Depends(get_current_user),
    _check_rating: Any = Depends(check_user_rating_complete),
):
    return await create_ticket_service(
        title=form_data.title,
        name=form_data.name,
        email=user_info["email"],
        email_pelapor=form_data.email_pelapor,
        contact_number=form_data.contact_number,
        description=form_data.description,
        location=form_data.location,
        ticket_status_id=form_data.ticket_status_id,
        priority_id=form_data.priority_id,
        flag_del=form_data.flag_del,
        file=file,
    )


@router_ticket.get("/{attachments_id}")
async def download_attachment(attachments_id: int):
    return await download_attachment_service(attachments_id)

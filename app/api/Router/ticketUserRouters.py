from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.ticketUserService import (
    close_ticketuser_service,
    get_all_ticket_userpic_service,
)
from app.core.websocket import websocket_manager
from app.pydantic.ticket.ticketAdminPydantic import TicketsPicResponse
from app.pydantic.ticket.ticketUserPydantic import TicketCloseResponse

router_ticket_user = APIRouter(
    prefix="/tickets", tags=["Tickets User"], dependencies=[Depends(get_current_user)]
)
# user_info = {"email": "derry.tri@bpkpenaburjakarta.or.id"}


@router_ticket_user.put("/close/{ticket_id}", response_model=TicketCloseResponse)
async def close_ticket_user_endpoint(ticket_id: int):
    return await close_ticketuser_service(ticket_id)


@router_ticket_user.get("/get-all-ticket-user", response_model=TicketsPicResponse)
async def get_all_ticket_userpic_endpoint(
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
    order_by: Literal["asc", "desc"] = "asc",
    kategori_id: Optional[int] = None,
    label_id: Optional[int] = None,
    user_info: dict = Depends(get_current_user),
):
    email = user_info["email"]
    result = await get_all_ticket_userpic_service(
        user_email=email,
        search=search,
        skip=skip,
        limit=limit,
        order_by=order_by,
        kategori_id=kategori_id,
        label_id=label_id,
    )
    await websocket_manager.broadcast_json(
        {
            "event": "tickets_admin",
            "user": user_info.get("email"),
            "data": jsonable_encoder(result),
            "timestamp": str(datetime.now()),
        }
    )

    return result

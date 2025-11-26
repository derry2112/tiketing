from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.ticketAdminServices import (
    close_ticket_admin_service,
    get_all_admin_tickets_service,
    hold_ticket_admin_service,
    unhold_ticket_admin_service,
    update_ticket_admin_response_status_service,
)
from app.core.websocket import websocket_manager
from app.pydantic.ticket.ticketAdminPydantic import (
    TicketAdminStatusResponse,
    TicketClosed,
    TicketHold,
    TicketHoldResponse,
    TicketsPicResponse,
    TicketUnhold,
    TicketUnholdResponse,
)

router_admin = APIRouter(
    prefix="/tickets", tags=["Tickets Admin"], dependencies=[Depends(get_current_user)]
)
# user_info = {"email": "derry.tri@bpkpenaburjakarta.or.id"}


@router_admin.get("/all", response_model=TicketsPicResponse)
async def get_all_admin_tickets_endpoint(
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
    order_by: Literal["asc", "desc"] = "asc",
    kategori_id: Optional[int] = None,
    label_id: Optional[int] = None,
    user_info: dict = Depends(get_current_user),
):
    result = await get_all_admin_tickets_service(
        search,
        skip,
        limit,
        order_by,
        kategori_id,
        label_id,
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


@router_admin.put("/hold/{ticket_pic_id}", response_model=TicketHoldResponse)
async def hold_ticket_admin_endpoint(data: TicketHold):
    return await hold_ticket_admin_service(data)


@router_admin.put("/unhold/{ticket_pic_id}", response_model=TicketUnholdResponse)
async def unhold_ticket_admin_endpoint(data: TicketUnhold):
    return await unhold_ticket_admin_service(data)


@router_admin.put("/close-multiple/{ticket_id}", response_model=TicketsPicResponse)
async def close_multiple_ticket_admin_endpoint(data: TicketClosed):
    return await close_ticket_admin_service(data)


@router_admin.put(
    "/response-status/{ticket_id}", response_model=TicketAdminStatusResponse
)
async def update_ticket_admin_response_status_endpoint(ticket_id: int):
    return await update_ticket_admin_response_status_service(ticket_id)

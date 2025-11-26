from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.encoders import jsonable_encoder

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.ticketPicService import (
    close_ticketpic_service,
    get_all_ticket_pics_service,
    update_ticket_pic_response_time_service,
    update_ticket_pic_service,
)
from app.core.websocket import websocket_manager
from app.pydantic.ticket.ticketPicPydantic import (
    CloseTicketPicResponse,
    TicketPicListResponse,
    TicketPicResponeOut,
    TicketPicResponse,
    TicketPicUpdate,
)

router_pic = APIRouter(
    prefix="/tickets", tags=["Ticket PIC"], dependencies=[Depends(get_current_user)]
)

# user_info = {"email": "admin.tools.psa@bpkpenaburjakarta.or.id"}


@router_pic.get("/get-all-pic/", response_model=TicketPicListResponse)
async def get_all_ticket_pics(
    user_info: dict = Depends(get_current_user),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    order_by: Optional[str] = Query(None),
):
    result = await get_all_ticket_pics_service(
        user_info=user_info, search=search, skip=skip, limit=limit, order_by=order_by
    )
    await websocket_manager.broadcast_json(
        {
            "event": "get_all_pics",
            "user": user_info.get("email"),
            "data": jsonable_encoder(result),
            "timestamp": str(datetime.now()),
        }
    )
    return result


@router_pic.put("/pic-response-status", response_model=TicketPicResponse)
async def update_ticket_pic_response_time_endpoint(
    data: TicketPicResponeOut, email: str, user_info: dict = Depends(get_current_user)
):
    email = user_info.get("email")
    data.ticket_pic_id = data.ticket_pic_id
    return await update_ticket_pic_response_time_service(data, email)


@router_pic.put(
    "/closed-ticket-pic-user/{ticket_pic_id}", response_model=CloseTicketPicResponse
)
async def close_ticketpic_endpoint(ticket_pic_id: int):
    return await close_ticketpic_service(ticket_pic_id)


@router_pic.put("/{ticket_pic_id}", response_model=TicketPicResponse)
async def update_ticket_pic_endpoint(ticket_pic_id: int, data: TicketPicUpdate):
    return await update_ticket_pic_service(ticket_pic_id, data)

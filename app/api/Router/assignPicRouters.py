from typing import List

from fastapi import APIRouter, Body, Depends, Path

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.assignPicService import (
    assign_pics_service,
    update_ticket_pic_service,
)
from app.pydantic.ticket.assignPicPydantic import AssignPicRequest, AssignPicsResponse

router_assign = APIRouter(
    prefix="/tickets", tags=["Tickets Admin"], dependencies=[Depends(get_current_user)]
)


@router_assign.post("/assign-pics/{ticket_id}", response_model=AssignPicsResponse)
async def assign_pics_endpoint(
    ticket_id: int = Path(...),
    users_roles: List[AssignPicRequest] = Body(...),
):
    return await assign_pics_service(ticket_id, users_roles)


@router_assign.put("/assign-pics/{ticket_pic_id}")
async def update_ticket_pic_endpoint(ticket_pic_id: int, data: AssignPicRequest):
    return await update_ticket_pic_service(ticket_pic_id, data)

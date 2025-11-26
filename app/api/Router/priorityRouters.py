from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.priorityService import (
    create_priority_service,
    delete_priority_service,
    get_all_priority_service,
    get_priority_by_id_service,
    update_priority_service,
)
from app.pydantic.status.priorityPydantic import (
    PriorityCreate,
    PriorityResponse,
    PriorityResponseId,
    PriorityUpdate,
)

router_priority = APIRouter(
    prefix="/priority",
    tags=["Master Priority"],
    dependencies=[Depends(get_current_user)],
)

# user_info = {"email": "derry@example"}


@router_priority.post("/created-priority", response_model=PriorityResponseId)
async def created_priority_endpoint(
    data: PriorityCreate, user_info: dict = Depends(get_current_user)
):
    return await create_priority_service(data, modified_by=user_info["email"])


@router_priority.get("/get-all-priority", response_model=PriorityResponse)
async def get_all_priority_endpoint():
    return await get_all_priority_service()


@router_priority.get("/{priority_id}", response_model=PriorityResponseId)
async def get_priority_by_idendpoint(priority_id: int):
    return await get_priority_by_id_service(priority_id)


@router_priority.put("/{priority_id}", response_model=PriorityResponseId)
async def update_priority_endpoint(
    priority_id: int, data: PriorityUpdate, user_info: dict = Depends(get_current_user)
):
    return await update_priority_service(
        priority_id, data, modified_by=user_info["email"]
    )


@router_priority.delete("/{priority_id}", response_model=PriorityResponseId)
async def delete_priority_endpoint(
    priority_id: int, user_info: dict = Depends(get_current_user)
):
    return await delete_priority_service(priority_id, modified_by=user_info["email"])

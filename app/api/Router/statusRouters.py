from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.statusServices import (
    create_status_service,
    delete_status_service,
    get_all_status_service,
    get_status_by_id_service,
    update_status_service,
)
from app.pydantic.status.statusPydantic import (
    StatusCreate,
    StatusResponse,
    StatusResponseId,
    StatusUpdate,
)

router_status = APIRouter(
    prefix="/status", tags=["Master Status"], dependencies=[Depends(get_current_user)]
)

# user_info = {"email": "derry@example"}


@router_status.post("/created-status", response_model=StatusResponseId)
async def creating_status_endpoint(
    data: StatusCreate, user_info: dict = Depends(get_current_user)
):
    return await create_status_service(data, modified_by=user_info["email"])


@router_status.get("/get-all-status", response_model=StatusResponse)
async def get_all_status_endpoint():
    return await get_all_status_service()


@router_status.get("/{status_id}", response_model=StatusResponseId)
async def get_status_by_id(status_id: int):
    return await get_status_by_id_service(status_id)


@router_status.put("/{status_id}", response_model=StatusResponseId)
async def update_status_endpoint(
    status_id: int, data: StatusUpdate, user_info: dict = Depends(get_current_user)
):
    return await update_status_service(status_id, data, modified_by=user_info["email"])


@router_status.delete("/{status_id}", response_model=StatusResponseId)
async def delete_status_endpoint(
    status_id: int, user_info: dict = Depends(get_current_user)
):
    return await delete_status_service(status_id, modified_by=user_info["email"])

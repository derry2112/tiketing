from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.gpItemServices import (
    create_gp_service,
    delete_gp_service,
    get_all_gp_service,
    get_gp_by_id_service,
    update_gp_service,
)
from app.pydantic.item.gpItemPydantic import (
    GPItemCreate,
    GPItemResponse,
    GPItemResponseId,
    GPItemUpdate,
)

router_gp = APIRouter(
    prefix="/gp", tags=["Master GP"], dependencies=[Depends(get_current_user)]
)


@router_gp.post("/created-gp", response_model=GPItemResponseId)
async def create_gp_endpoint(
    data: GPItemCreate, user_info: dict = Depends(get_current_user)
):
    return await create_gp_service(data, modified_by=user_info["email"])


@router_gp.get("/get-all-gp", response_model=GPItemResponse)
async def get_all_gp_endpoint():
    return await get_all_gp_service()


@router_gp.get("/{gp_id}", response_model=GPItemResponseId)
async def get_item_by_id_endpoint(gp_id: int):
    return await get_gp_by_id_service(gp_id)


@router_gp.put("/{gp_id}", response_model=GPItemResponseId)
async def update_gp_endpoint(
    gp_id: int, data: GPItemUpdate, user_info: dict = Depends(get_current_user)
):
    return await update_gp_service(gp_id, data, modified_by=user_info["email"])


@router_gp.delete("/{gp_id}", response_model=GPItemResponseId)
async def delete_gp_endpoint(gp_id: int, user_info: dict = Depends(get_current_user)):
    return await delete_gp_service(gp_id, modified_by=user_info["email"])

from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.itemServices import (
    create_item_service,
    delete_item_service,
    get_all_item_service,
    get_item_by_id_service,
    update_item_service,
)
from app.pydantic.item.itemsPydantic import (
    ItemCreate,
    ItemResponse,
    ItemResponseId,
    ItemUpdate,
)

router_items = APIRouter(
    prefix="/item", tags=["Master Items"], dependencies=[Depends(get_current_user)]
)

# user_info = {"email": "derry@example"}


@router_items.post("/created-item", response_model=ItemResponseId)
async def create_item_endpoint(
    data: ItemCreate, user_info: dict = Depends(get_current_user)
):
    return await create_item_service(data, modified_by=user_info["email"])


@router_items.get("/get-all-item", response_model=ItemResponse)
async def get_all_item_endpoint(_user_info: dict = Depends(get_current_user)):
    return await get_all_item_service()


@router_items.get("/{item_id}", response_model=ItemResponseId)
async def get_item_by_id_endpoint(
    item_id: int, _user_info: dict = Depends(get_current_user)
):
    return await get_item_by_id_service(item_id)


@router_items.put("/{item_id}", response_model=ItemResponseId)
async def update_item_endpoint(
    item_id: int, data: ItemUpdate, user_info: dict = Depends(get_current_user)
):
    return await update_item_service(item_id, data, modified_by=user_info["email"])


@router_items.delete("/{item_id}", response_model=ItemResponseId)
async def delete_item_endpoint(
    item_id: int, user_info: dict = Depends(get_current_user)
):
    return await delete_item_service(item_id, modified_by=user_info["email"])

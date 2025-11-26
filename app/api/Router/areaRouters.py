from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.areaServices import (
    create_area_service,
    delete_area_service,
    get_all_area_service,
    get_area_by_id_service,
    update_area_service,
)
from app.pydantic.area.areaPydantic import (
    AreaCreate,
    AreaResponse,
    AreaResponseId,
    AreaUpdate,
)

router_area = APIRouter(
    prefix="/areas", tags=["Master Area"], dependencies=[Depends(get_current_user)]
)


@router_area.post("/created-area", response_model=AreaResponseId)
async def create_area_endpoint(
    data: AreaCreate, user_info: dict = Depends(get_current_user)
):
    return await create_area_service(data, modified_by=user_info["email"])


@router_area.get("/get-all-areas", response_model=AreaResponse)
async def get_all_area_endpoint():
    return await get_all_area_service()


@router_area.get("/{area_id}", response_model=AreaResponseId)
async def get_area_by_id_endpoint(area_id: int):
    return await get_area_by_id_service(area_id)


@router_area.put("/{area_id}", response_model=AreaResponseId)
async def update_area_endpoint(
    area_id: int, data: AreaUpdate, user_info: dict = Depends(get_current_user)
):
    return await update_area_service(area_id, data, modified_by=user_info["email"])


@router_area.delete("/{area_id}", response_model=AreaResponseId)
async def delete_item_endpoint(
    area_id: int, user_info: dict = Depends(get_current_user)
):
    return await delete_area_service(area_id, modified_by=user_info["email"])

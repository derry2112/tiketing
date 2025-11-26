from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.wilayahServices import (
    create_wilayah_service,
    delete_wilayah_service,
    get_all_wilayah_service,
    get_wilayah_by_id_service,
    update_wilayah_service,
)
from app.pydantic.area.wilayahPydantic import (
    WilayahCreate,
    WilayahResponse,
    WilayahResponseId,
    WilayahUpdate,
)

router_wilayah = APIRouter(
    prefix="/wilayah", tags=["Master Wilayah"], dependencies=[Depends(get_current_user)]
)


@router_wilayah.post("/created-wilayah", response_model=WilayahResponseId)
async def create_wilayah_endpoint(
    data: WilayahCreate,
    user_info: dict = Depends(get_current_user),
):

    return await create_wilayah_service(data, modified_by=user_info["email"])


@router_wilayah.get("/get-all-wilayah", response_model=WilayahResponse)
async def get_all_wilayah_endpoint(_user_info: dict = Depends(get_current_user)):
    return await get_all_wilayah_service()


@router_wilayah.get("/{wilayah_id}", response_model=WilayahResponseId)
async def get_wilayah_by_id_endpoint(
    wilayah_id: int,
    _user_info: dict = Depends(get_current_user),
):
    return await get_wilayah_by_id_service(wilayah_id)


@router_wilayah.put("/{wilayah_id}", response_model=WilayahResponseId)
async def update_wilayah_endpoint(
    wilayah_id: int,
    data: WilayahUpdate,
    user_info: dict = Depends(get_current_user),
):
    return await update_wilayah_service(
        wilayah_id, data, modified_by=user_info["email"]
    )


@router_wilayah.delete("/{wilayah_id}", response_model=WilayahResponseId)
async def delete_wilayah_endpoint(
    wilayah_id: int,
    user_info: dict = Depends(get_current_user),
):
    return await delete_wilayah_service(wilayah_id, modified_by=user_info["email"])

from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.satuanServices import (
    create_satuan_service,
    delete_satuan_service,
    get_all_satuan_service,
    get_satuan_by_id_service,
    update_satuan_service,
)
from app.pydantic.item.satuanPydantic import (
    SatuanCreate,
    SatuanResponse,
    SatuanResponseId,
    SatuanUpdate,
)

router_satuan = APIRouter(
    prefix="/satuan", tags=["Master Satuan"], dependencies=[Depends(get_current_user)]
)

# user_info = {"email": "derry@example"}


@router_satuan.post("/created-satuan", response_model=SatuanResponseId)
async def create_satuan_endpoint(
    data: SatuanCreate, user_info: dict = Depends(get_current_user)
):
    return await create_satuan_service(data, modified_by=user_info["email"])


@router_satuan.get("/get-all-satuan", response_model=SatuanResponse)
async def get_all_satuan_endpoint():
    return await get_all_satuan_service()


@router_satuan.get("/{satuan_id}", response_model=SatuanResponseId)
async def get_satuan_by_id_endpoint(
    satuan_id: int,
):
    return await get_satuan_by_id_service(satuan_id)


@router_satuan.put("/{satuan_id}", response_model=SatuanResponseId)
async def update_satuan_endpoint(
    satuan_id: int, data: SatuanUpdate, user_info: dict = Depends(get_current_user)
):

    return await update_satuan_service(satuan_id, data, modified_by=user_info["email"])


@router_satuan.delete("/{satuan_id}", response_model=SatuanResponseId)
async def delete_satuan_endpoint(
    satuan_id: int, user_info: dict = Depends(get_current_user)
):

    return await delete_satuan_service(satuan_id, modified_by=user_info["email"])

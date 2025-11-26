from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, Query

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.suratjalanServices import (
    create_multiple_surat_jalan,
    get_all_surat_jalan_service,
    get_qr_file_service,
    get_surat_jalan_by_id_service,
)
from app.pydantic.suratjalan.suratjalanPydantic import (
    BaseResponse,
    SuratJalanCreate,
    SuratJalanResponse,
)

router_suratjalan = APIRouter(
    prefix="/surat-jalan",
    tags=["Surat Jalan"],
    dependencies=[Depends(get_current_user)],
)
# user_info = {"email": "derry.tri@bpkpenaburjakarta.or.id"}


@router_suratjalan.post("/created-suratjalan", response_model=BaseResponse)
async def create_multiple_surat_jalan_endpoint(
    items: List[SuratJalanCreate], user_info: dict = Depends(get_current_user)
):
    return await create_multiple_surat_jalan(items, user_info)


@router_suratjalan.get("/", response_model=BaseResponse)
async def get_all_surat_jalan_endpoint(
    search: Optional[str] = Query(""),
    skip: int = Query(0),
    limit: int = Query(10),
    sort_by: Literal["id", "nama_barang", "nomor", "created_at"] = Query("created_at"),
):
    result = SuratJalanResponse(search=search, skip=skip, limit=limit, sort_by=sort_by)

    return await get_all_surat_jalan_service(result)


@router_suratjalan.get("/{surat_jalan_id}", response_model=BaseResponse)
async def get_surat_jalan_by_id_endpoint(surat_jalan_id: int):
    return await get_surat_jalan_by_id_service(surat_jalan_id)


@router_suratjalan.get("/qr-suratjalan/{file_name}")
async def get_qr_file_endpoint(file_name: str):
    return await get_qr_file_service(file_name)

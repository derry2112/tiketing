from typing import List, Literal, Optional

from fastapi import APIRouter, Query

from app.api.Service.lemburServices import (
    create_multiple_lembur_service,
    get_all_lembur_service,
    get_lembur_by_id_service,
    get_qr_file_service,
)
from app.pydantic.lembur.lemburPydantic import (
    LemburCreate,
    LemburDetailResponse,
    LemburResponse,
    PaginatedLemburResponse,
)

router_lembur = APIRouter(
    prefix="/lembur",
    tags=["Lembur"],
    # dependencies=[Depends(get_current_user)]
)


@router_lembur.post("/create-lembur", response_model=dict)
async def create_multiple_lembur_endpoint(items: List[LemburCreate]):
    return await create_multiple_lembur_service(items)


@router_lembur.get("/", response_model=PaginatedLemburResponse)
async def get_all_lembur_endpoint(
    # data: LemburResponse = Depends(),
    search: Optional[str] = Query(""),
    skip: int = Query(0),
    limit: int = Query(10),
    order_by: Literal["asc", "desc"] = "asc",
    sort_by: Literal["id", "penerima", "penanggung_jawab", "created_at"] = Query(
        "created_at"
    ),
):
    result = LemburResponse(
        search=search, skip=skip, limit=limit, order_by=order_by, sort_by=sort_by
    )
    return await get_all_lembur_service(result)


@router_lembur.get("/qr-lembur/{file_name}")
async def get_qr_file_endpoint(file_name: str):
    return await get_qr_file_service(file_name)


@router_lembur.get("/{lembur_id}", response_model=LemburDetailResponse)
async def get_lembur_by_id_endpoint(lembur_id: int):
    return await get_lembur_by_id_service(lembur_id)

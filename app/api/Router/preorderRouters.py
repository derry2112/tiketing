from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.preorderServices import (
    create_preorders_service,
    get_all_preorders_service,
    get_preorder_service,
)
from app.pydantic.preorder.preorderPydantic import PreOrderBatchCreate, PreOrderResponse

router_preorder = APIRouter(
    prefix="/preorders", tags=["PreOrder"], dependencies=[Depends(get_current_user)]
)


@router_preorder.post("/created-preoder")
async def create_preorders_endpoint(payload: PreOrderBatchCreate):
    return await create_preorders_service(payload)


@router_preorder.get("/")
async def get_all_preorders_endpoint(
    # data: PreOrderResponse = Depends()
    search: Optional[str] = Query(""),
    skip: int = Query(0),
    limit: int = Query(10),
    sort_by: Literal["id", "nama_barang", "kode_preorder", "created_at"] = Query(
        "created_at"
    ),
):
    result = PreOrderResponse(search=search, skip=skip, limit=limit, sort_by=sort_by)
    return await get_all_preorders_service(result)


@router_preorder.get("/{preorder_id}")
async def get_preorder_endpoint(preorder_id: int):
    return await get_preorder_service(preorder_id)

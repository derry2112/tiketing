from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, Query

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.memoServices import (
    create_multiple_memo_service,
    get_all_memos_service,
    get_memo_by_id_service,
    get_qr_file_service,
)
from app.pydantic.memo.memoPydantic import MemoCreate, MemoListResponse, MemoResponse

router_memo = APIRouter(
    prefix="/memo", tags=["Memo"], dependencies=[Depends(get_current_user)]
)

# user_info = {"email": "derry.tri@bpkpenaburjakarta.or.id"}


@router_memo.post("/create-memo", response_model=MemoListResponse)
async def create_multiple_memo_endpoint(
    items: List[MemoCreate], user_info: dict = Depends(get_current_user)
):
    return await create_multiple_memo_service(items, user_info)


@router_memo.get("/", response_model=MemoListResponse)
async def get_all_memos_endpoint(
    search: Optional[str] = Query(""),
    skip: int = Query(0),
    limit: int = Query(10),
    sort_by: Literal["id", "penerima", "pengirim", "created_at"] = Query("created_at"),
):
    result = MemoResponse(search=search, skip=skip, limit=limit, sort_by=sort_by)
    return await get_all_memos_service(result)


@router_memo.get("/{memo_id}", response_model=MemoListResponse)
async def get_memo_by_id_endpoint(memo_id: int):
    return await get_memo_by_id_service(memo_id)


@router_memo.get("/qr-memo/{file_name}")
async def get_qr_file_endpoint(file_name: str):
    return await get_qr_file_service(file_name)

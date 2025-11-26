from typing import Optional

from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.userAreaServices import (
    create_userarea_service,
    get_all_userarea_service,
    get_userarea_by_areaid_service,
    update_userarea_service,
)
from app.pydantic.user.userAreaPydantic import UserAreaCreate, UserAreaUpdate

router_user_area = APIRouter(
    prefix="/user-areas",
    tags=["Master User Area"],
    dependencies=[Depends(get_current_user)],
)

# user_info = {"email": "derry.tri@bpkpenaburjakarta.or.id"}


@router_user_area.post("/create-users")
async def create_userarea_endpoint(
    data: UserAreaCreate,
    user_info: dict = Depends(get_current_user),
):
    return await create_userarea_service(data, modified_by=user_info["email"])


@router_user_area.get("/get-all-user-area")
async def get_all_user_areas_endpoint(
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
):
    return await get_all_userarea_service(search, skip, limit)


@router_user_area.get("/{area_id}")
async def get_userarea_by_id_endpoint(
    area_id: int,
):
    return await get_userarea_by_areaid_service(area_id)


@router_user_area.put("/update-users/{user_id}")
async def update_userarea_endpoint(
    user_id: int,
    data: UserAreaUpdate,
    user_info: dict = Depends(get_current_user),
):
    return await update_userarea_service(user_id, data, modified_by=user_info["email"])

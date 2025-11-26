from typing import List

from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.userSearchServices import (
    create_users_service,
    search_users_service,
)
from app.pydantic.user.userSearchPydantic import (
    CreatedUsersResponse,
    UserCreate,
    UserSearchResponse,
)

router_search_user = APIRouter(
    prefix="/users",
    tags=["Tickets User"],
    dependencies=[Depends(get_current_user)],
)


@router_search_user.get("/search", response_model=UserSearchResponse)
async def search_users_enpoint(keyword: str):
    return await search_users_service(keyword)


@router_search_user.post("/create", response_model=CreatedUsersResponse)
async def create_users_endpoint(users: List[UserCreate]):
    return await create_users_service(users)

from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.rolesServices import (
    get_all_main_roles_service,
    get_main_role_by_id_service,
)
from app.pydantic.user.rolesPydantic import MainRoleResponse, MainRoleResponseId

router_roles = APIRouter(
    prefix="/roles", tags=["Master Roles"], dependencies=[Depends(get_current_user)]
)


@router_roles.get("/get-all-roles", response_model=MainRoleResponse)
async def get_all_main_roles():
    return await get_all_main_roles_service()


@router_roles.get("/{role_id}", response_model=MainRoleResponseId)
async def get_main_role_by_id(role_id: int):
    return await get_main_role_by_id_service(role_id)

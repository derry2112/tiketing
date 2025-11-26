from typing import List

from fastapi.responses import JSONResponse
from tortoise.expressions import Q
from tortoise.transactions import in_transaction

from app.core.logging import logger
from app.model.masterModel.rolesModel import User
from app.pydantic.user.userSearchPydantic import (  # UserSearchResponse,
    UserCreate,
    UserItem,
    UserResponse,
)


async def search_users_service(keyword: str, limit: int = 10) -> JSONResponse:
    try:
        logger.info("Searching users with keyword='%s'", keyword)

        users = (
            await User.filter(Q(email__startswith=keyword))
            .order_by("email")
            .limit(limit)
        )

        if not users:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "error",
                    "message": "No users found",
                    "data": [],
                },
            )

        result = [UserItem(email=user.email).model_dump() for user in users]
        # result = [UserItem(email=user.email, name=user.name) for user in users]

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Users retrieved successfully",
                "data": result,
            },
        )

    except Exception:
        logger.exception("Unexpected error while searching users keyword='%s'", keyword)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "Internal server error",
                "data": [],
            },
        )


async def create_users_service(users: List[UserCreate]):
    created_users = []
    async with in_transaction():
        for user_data in users:
            user = await User.create(
                email=user_data.email,
                name=user_data.name,
                role_id=user_data.role_id,
                sub_role_id=user_data.sub_role_id,
            )
            created_users.append(user)

    return JSONResponse(
        content={
            "status": "success",
            "message": f"{len(created_users)} user(s) berhasil dibuat",
            "data": [UserResponse.from_orm(u).dict() for u in created_users],
        }
    )

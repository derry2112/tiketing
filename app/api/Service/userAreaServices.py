from typing import Optional

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from tortoise.exceptions import IntegrityError
from tortoise.expressions import Q

from app.core.logging import logger
from app.model.masterModel.rolesModel import User, UserArea
from app.pydantic.user.userAreaPydantic import UserAreaCreate


async def create_userarea_service(data: UserAreaCreate, modified_by: str):
    try:
        logger.info(f"Creating new user with data={data}")

        existing = await User.get_or_none(email=data.email, deleted_at=None)
        if existing:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": f"User with email '{data.email}' already exists",
                },
            )

        user = await User.create(
            email=data.email,
            name=data.name,
            role_id=data.role_id,
            sub_role_id=data.sub_role_id,
            modified_by=modified_by,
        )

        if data.area_ids:
            for area_id in data.area_ids:
                await UserArea.create(user_id=user.id, area_id=area_id)

        user = (
            await User.filter(id=user.id)
            .prefetch_related("role", "sub_role", "user_areas__area__kd_wilayah")
            .first()
        )

        result = {
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role.role_name if user.role else None,
            "sub_role": user.sub_role.sub_role_name if user.sub_role else None,
            "areas": [
                {
                    "id": ua.area.id,
                    "area_name": ua.area.area_name,
                    "wilayah": ua.area.kd_wilayah.wilayah,
                }
                for ua in user.user_areas
            ],
            "modified_by": user.modified_by,
            "updated_at": user.updated_at.isoformat(),
        }

        return JSONResponse(
            status_code=201,
            content={
                "status": "success",
                "message": "User created successfully",
                "data": result,
            },
        )

    except IntegrityError as e:
        logger.error(f"Integrity error: {e}")
        return JSONResponse(
            status_code=400,
            content={"status": "error", "message": "Invalid role or area reference"},
        )
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)},
        )


async def get_all_userarea_service(
    search: Optional[str] = None, skip: int = 0, limit: int = 10
):
    try:
        logger.info(
            f"Fetching users with areas | search={search} | skip={skip} | limit={limit}"
        )

        query = Q(deleted_at=None)
        if search:
            query &= Q(email__icontains=search)

        total_count = await User.filter(query).count()

        users = (
            await User.filter(query)
            .prefetch_related("role", "sub_role", "user_areas__area__kd_wilayah")
            .order_by("name")
            .offset(skip)
            .limit(limit)
        )

        if not users:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "error",
                    "message": "No users found",
                    "data": [],
                    "total": total_count,
                },
            )

        result = []
        for user in users:
            result.append(
                {
                    "id": user.id,
                    "email": user.email,
                    "name": user.name,
                    "role": user.role.role_name if user.role else None,
                    "sub_role": user.sub_role.sub_role_name if user.sub_role else None,
                    "areas": [
                        {
                            "id": ua.area.id,
                            "area_name": ua.area.area_name,
                            "wilayah": ua.area.kd_wilayah.wilayah,
                        }
                        for ua in user.user_areas
                    ],
                    "modified_by": user.modified_by,
                    "updated_at": (
                        user.updated_at.isoformat() if user.updated_at else None
                    ),
                }
            )

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Users retrieved successfully",
                "total": total_count,
                "skip": skip,
                "limit": limit,
                "data": result,
            },
        )

    except Exception as e:
        logger.error(f"Error retrieving all users: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": str(e),
                "data": [],
            },
        )


async def get_userarea_by_areaid_service(area_id: int):
    try:
        logger.info(f"Fetching users with area_id={area_id}")

        users = (
            await User.filter(user_areas__area_id=area_id, deleted_at=None)
            .prefetch_related("role", "sub_role", "user_areas__area__kd_wilayah")
            .order_by("name")
        )

        if not users:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "error",
                    "message": f"No users found for area_id={area_id}",
                    "data": [],
                },
            )

        result = []
        for user in users:
            area_obj = None
            if user.user_areas:
                ua = user.user_areas[0]
                area_obj = {
                    "id": ua.area.id,
                    "area_name": ua.area.area_name,
                    "wilayah": ua.area.kd_wilayah.wilayah,
                }

            result.append(
                {
                    "id": user.id,
                    "email": user.email,
                    "name": user.name,
                    "role": user.role.role_name if user.role else None,
                    "sub_role": user.sub_role.sub_role_name if user.sub_role else None,
                    "area": area_obj,  # bukan "areas" lagi
                    "modified_by": user.modified_by,
                    "updated_at": (
                        user.updated_at.isoformat() if user.updated_at else None
                    ),
                }
            )

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": f"Users retrieved successfully for area_id={area_id}",
                "total": len(result),
                "data": result,
            },
        )

    except Exception as e:
        logger.error(f"Error retrieving users by area_id={area_id}: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": str(e),
                "data": [],
            },
        )


async def update_userarea_service(user_id: int, data, modified_by: str):
    try:
        logger.info(f"Updating user_id={user_id} with data={data}")

        user = await User.get_or_none(id=user_id, deleted_at=None)
        if not user:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "error",
                    "message": f"User with id={user_id} not found",
                },
            )

        update_data = data.dict(exclude_unset=True)

        for field, value in update_data.items():
            if field != "area_ids" and value is not None:
                setattr(user, field, value)

        user.modified_by = modified_by
        await user.save()

        if "area_ids" in update_data:
            area_ids = update_data["area_ids"]
            await UserArea.filter(user_id=user.id).delete()

            if area_ids:
                await UserArea.bulk_create(
                    [UserArea(user_id=user.id, area_id=area_id) for area_id in area_ids]
                )
                logger.info(f"Updated user areas for user_id={user.id}: {area_ids}")

        updated_user = (
            await User.filter(id=user.id)
            .prefetch_related("role", "sub_role", "user_areas__area__kd_wilayah")
            .first()
        )

        data_dict = {
            "id": updated_user.id,
            "email": updated_user.email,
            "name": updated_user.name,
            "role": updated_user.role.role_name if updated_user.role else None,
            "sub_role": (
                updated_user.sub_role.sub_role_name if updated_user.sub_role else None
            ),
            "areas": [
                {
                    "id": ua.area.id,
                    "area_name": ua.area.area_name,
                    "wilayah": ua.area.kd_wilayah.wilayah,
                }
                for ua in updated_user.user_areas
            ],
            "modified_by": updated_user.modified_by,
            "updated_at": updated_user.updated_at.isoformat(),
        }

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder(
                {
                    "status": "success",
                    "message": "User updated successfully",
                    "data": data_dict,
                }
            ),
        )

    except Exception as e:
        logger.error(f"Error updating user: {e}")
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder({"status": "error", "message": str(e)}),
        )

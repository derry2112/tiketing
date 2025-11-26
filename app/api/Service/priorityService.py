from datetime import datetime

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.core.logging import logger
from app.model.masterModel.priorityModel import PriorityStatus
from app.pydantic.status.priorityPydantic import (
    PriorityCreate,
    PriorityOut,
    PriorityUpdate,
)


async def create_priority_service(data: PriorityCreate, modified_by: str):
    try:
        logger.info("Checking duplicate for Priority: %s", data.dict())
        existing_priority = await PriorityStatus.filter(
            status_name=data.priority
        ).exists()

        if existing_priority:
            logger.warning("Duplicate Priority found: %s", data.priority)
            return JSONResponse(
                content={
                    "message": f"Priority '{data.priority}' already exists",
                    "data": None,
                },
                status_code=409,
            )

        logger.info("Creating Priority with data: %s", data.dict())
        priority = await PriorityStatus.create(
            status_name=data.priority, modified_by=modified_by
        )
        if not priority:
            logger.warning("Failed to create priority")
            return JSONResponse(
                status_code=400, content={"message": "Failed to create Priority"}
            )

        logger.info("Priority created successfully with ID: %s", priority.id)
        return JSONResponse(
            status_code=201,
            content={
                "message": "Priority created successfully",
                "data": PriorityOut.model_validate(
                    priority, from_attributes=True
                ).model_dump(mode="json"),
            },
        )

    except Exception as e:
        logger.error("Error creating Priority: %s", e)
        return JSONResponse(
            status_code=500, content={"message": f"Error creating Priority: {str(e)}"}
        )


async def get_all_priority_service():
    try:
        logger.info("Fetching all Priority")
        priorities = await PriorityStatus.filter(deleted_at=None).all()
        if not priorities:
            logger.warning("No Priority data found")
            return JSONResponse(status_code=404, content={"message": "Data not found"})

        data = [
            PriorityOut.model_validate(u, from_attributes=True).model_dump(mode="json")
            for u in priorities
        ]
        logger.info("Found %s Priority entries", len(priorities))
        return JSONResponse(
            status_code=200,
            content={"message": "Priority retrieved successfully", "data": data},
        )

    except Exception as e:
        logger.error("Error retrieving Priority: %s", e)
        return JSONResponse(
            status_code=500, content={"message": f"Error retrieving Priority: {str(e)}"}
        )


async def get_priority_by_id_service(priority_id: int):
    try:
        logger.info("Fetching Priority with ID: %s", priority_id)
        priority = await PriorityStatus.get_or_none(id=priority_id, deleted_at=None)
        if not priority:
            return JSONResponse(status_code=404, content={"message": "Data not found"})

        return JSONResponse(
            status_code=200,
            content={
                "message": "Priority retrieved successfully",
                "data": PriorityOut.model_validate(priority).model_dump(mode="json"),
            },
        )

    except Exception as e:
        logger.error("Error retrieving Priority: %s", e)
        return JSONResponse(
            status_code=500, content={"message": f"Error retrieving Priority: {str(e)}"}
        )


async def update_priority_service(
    priority_id: int, data: PriorityUpdate, modified_by: str
):
    try:
        update_data = data.model_dump(exclude_unset=True)
        logger.info("Updating Priority ID: %s with data: %s", priority_id, update_data)

        priority = await PriorityStatus.get_or_none(id=priority_id, deleted_at=None)
        if not priority:
            return JSONResponse(status_code=404, content={"message": "Data not found"})

        for field, value in update_data.items():
            setattr(priority, field, value)

        priority.modified_by = modified_by
        await priority.save()

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder(
                {
                    "message": "Priority updated successfully",
                    "data": PriorityOut.model_validate(
                        priority, from_attributes=True
                    ).model_dump(mode="json"),
                }
            ),
        )

    except Exception as e:
        logger.error("Error updating Priority: %s", e)
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder({"message": f"Error updating Priority: {str(e)}"}),
        )


async def delete_priority_service(priority_id: int, modified_by: str):
    try:
        logger.info("Soft deleting Priority with ID: %s", priority_id)
        priority = await PriorityStatus.get_or_none(id=priority_id, deleted_at=None)
        if not priority:
            return JSONResponse(status_code=404, content={"message": "Data not found"})

        priority.deleted_at = datetime.now()
        priority.modified_by = modified_by
        await priority.save()

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder(
                {
                    "message": "Priority soft deleted successfully",
                    "data": PriorityOut.model_validate(priority).dict(),
                }
            ),
        )

    except Exception as e:
        logger.error("Error soft deleting Priority: %s", e)
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder(
                {"message": f"Error soft deleting Priority: {str(e)}"}
            ),
        )

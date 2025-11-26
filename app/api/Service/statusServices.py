from datetime import datetime

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.core.logging import logger
from app.model.masterModel.kategoriModel import KategoriTiket
from app.pydantic.status.statusPydantic import (
    StatusCreate,
    StatusOut,
    StatusResponse,
    StatusResponseId,
    StatusUpdate,
)


async def create_status_service(data: StatusCreate, modified_by: str) -> JSONResponse:

    try:

        logger.info("Checking duplicate for Status: %s", data.dict())
        existing_kategori = await KategoriTiket.get_or_none(
            kategori_name=data.kategori_name
        )

        if existing_kategori:
            logger.warning("Duplicate Status found: %s", data.kategori_name)
            return JSONResponse(
                content={
                    "message": f"Status with name"
                    f"'{data.kategori_name}' already exists",
                    "data": None,
                },
                status_code=409,
            )

        logger.info("Creating Status with data: %s", data.dict())
        status = await KategoriTiket.create(**data.dict(), modified_by=modified_by)
        if not status:
            logger.warning("Failed to create status")
            return JSONResponse(
                status_code=400,
                content={"message": "Failed to create Status", "data": None},
            )

        logger.info("Status created successfully with ID: %s", status.id)
        return JSONResponse(
            status_code=201,
            content=jsonable_encoder(
                {
                    "message": "Status created successfully",
                    "data": StatusOut.model_validate(status),
                }
            ),
        )

    # except IntegrityError:
    #     logger.warning("Duplicate Status with name: %s", data.kategori_name)
    #     return JSONResponse(
    #         status_code=409,
    #         content={
    #             "message": f"Status with name '{data.kategori_name}' already exists",
    #             "data": None,
    #         },
    #     )

    except Exception as e:
        logger.error("Error creating Status: %s", e)
        return JSONResponse(
            status_code=500,
            content={"message": f"Error creating Status: {str(e)}", "data": None},
        )


async def get_all_status_service() -> StatusResponse:
    try:
        logger.info("Fetching all Status")
        status = await KategoriTiket.filter(deleted_at=None).all()
        if not status:
            logger.warning("Data not found")
            return StatusResponse(message="Data not found", data=None)

        logger.info("Status found %d entries", len(status))
        return StatusResponse(
            message="Status retrieved successfully",
            data=[StatusOut.model_validate(u) for u in status],
        )

    except Exception as e:
        logger.error("Error retrieving Status: %s", e)
        return StatusResponse(
            message=f"Error retrieving Status: %s, {str(e)}", data=None
        )


async def get_status_by_id_service(status_id: int) -> StatusResponseId:
    try:
        logger.info("Fetching Status with ID: %s", status_id)
        status = await KategoriTiket.get_or_none(id=status_id, deleted_at=None)
        if not status:
            logger.warning("Status ID %s not found", status_id)
            return StatusResponseId(message="Data not found", data=None)

        logger.info("Status retrieved successfully with ID: %s", status_id)
        return StatusResponseId(
            message="Status retrieved successfully",
            data=StatusOut.model_validate(status),
        )

    except Exception as e:
        logger.error("Error retrieving Status: %s", e)
        return StatusResponseId(message=f"Error retrieving Status: {str(e)}", data=None)


async def update_status_service(
    status_id: int, data: StatusUpdate, modified_by: str
) -> dict:
    try:
        update_data = data.dict(exclude_unset=True)
        logger.info(
            "Updating Status with ID: %s, data: %s, modified_by: %s",
            status_id,
            update_data,
            modified_by,
        )

        status = await KategoriTiket.get_or_none(id=status_id, deleted_at=None)
        if not status:
            logger.warning("Status ID %s not found for update", status_id)
            return StatusResponseId(message="Data not found", data=None)

        for (
            field,
            value,
        ) in update_data.items():
            setattr(status, field, value)

        await status.save()

        logger.info("Status update successfully with Status: %s", status_id)
        return StatusResponseId(
            message="Status successfully", data=StatusOut.model_validate(status)
        )

    except Exception as e:
        logger.error("Error updating Status: %s", e)
        return StatusResponseId(message=f"Error updating Status: {str(e)}", data=None)


async def delete_status_service(status_id: int, modified_by: str):
    try:
        logger.info("Soft deleting Status with ID: %s", status_id)
        status = await KategoriTiket.get_or_none(id=status_id, deleted_at=None)
        if not status:
            logger.warning("Status ID %s not found for soft delete", status_id)

        status.deleted_at = datetime.now()
        status.modified_by = modified_by

        await status.save()

        logger.info("Status soft deleting deleted successfully with ID: %s", status_id)
        return StatusResponseId(
            message="Status soft deleted successfully",
            data=StatusOut.model_validate(status),
        )

    except Exception as e:
        logger.error("Error soft deleting Status: %s", e)
        return StatusResponseId(
            message=f"Error soft deleting Status: {str(e)}", data=None
        )

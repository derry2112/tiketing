from datetime import datetime

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from tortoise.exceptions import (
    DoesNotExist,
    IntegrityError,
    OperationalError,
    ValidationError,
)

from app.core.logging import logger
from app.model.masterItem.itemModels import MasterGP
from app.pydantic.item.gpItemPydantic import (
    GPItemCreate,
    GPItemOut,
    GPItemResponse,
    GPItemResponseId,
    GPItemUpdate,
)


async def create_gp_service(data: GPItemCreate, modified_by: str):
    try:
        logger.info("Creating GPItem with data: %s", data.dict())
        gp = await MasterGP.create(**data.dict(), modified_by=modified_by)
        if not gp:
            logger.warning("Failed to create GPItem")
            return JSONResponse(
                status_code=400,
                content=GPItemResponseId(
                    message="Failed to create GPItem", data=None
                ).dict(),
            )

        logger.info("GPItem created successfully with ID: %s", gp.id)
        return JSONResponse(
            status_code=201,
            content=GPItemResponseId(
                message="GPItem created successfully",
                data=GPItemOut.model_validate(gp).model_dump(by_alias=True),
            ).dict(),
        )

    except Exception as e:
        logger.error("Error creating GPItem: %s", e)
        return JSONResponse(
            status_code=500,
            content=GPItemResponseId(
                message=f"Error creating GPItem: {str(e)}", data=None
            ).dict(),
        )


async def get_all_gp_service():
    try:
        logger.info("Fetching all GPItems")
        gp = await MasterGP.filter(deleted_at=None).all()

        if not gp:
            logger.warning("Data not found")
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder(
                    GPItemResponse(message="Data not found", data=None)
                ),
            )

        data = [GPItemOut.model_validate(item).model_dump(by_alias=True) for item in gp]

        logger.info("GPItems retrieved successfully")
        return JSONResponse(
            status_code=200,
            content=jsonable_encoder(
                GPItemResponse(message="GPItems retrieved successfully", data=data)
            ),
        )

    except DoesNotExist:
        return JSONResponse(
            status_code=404,
            content=jsonable_encoder(
                GPItemResponse(message="GPItem not found", data=None)
            ),
        )

    except IntegrityError as e:
        return JSONResponse(
            status_code=400,
            content=jsonable_encoder(
                GPItemResponse(message=f"Integrity error: {str(e)}", data=None)
            ),
        )

    except OperationalError as e:
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder(
                GPItemResponse(
                    message=f"Database operational error: {str(e)}", data=None
                )
            ),
        )

    except ValidationError as e:
        return JSONResponse(
            status_code=422,
            content=jsonable_encoder(
                GPItemResponse(message=f"Validation error: {str(e)}", data=None)
            ),
        )

    except Exception as e:
        logger.exception("Unexpected error retrieving GPItems: %s", e)
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder(
                GPItemResponse(message=f"Unexpected error: {str(e)}", data=None)
            ),
        )


async def get_gp_by_id_service(gp_id: int) -> GPItemResponseId:
    try:
        logger.info("Fetching GPItems with ID: %s", gp_id)
        gp = await MasterGP.get_or_none(id=gp_id, deleted_at=None)
        if not gp:
            logger.warning("GPIitems %s not found", gp_id)
            return GPItemResponseId(message="Data not found", data=None)

        logger.info("GPItems retrieved successfully with ID: %s", gp_id)
        return GPItemResponseId(
            message="GPItems retrieved successfully",
            data=GPItemOut.model_validate(gp).model_dump(by_alias=True),
        )

    except Exception as e:
        logger.error("Error retrieving GP: %s", e)
        return GPItemResponseId(message=f"Error retrieving GP: {str(e)}", data=None)


async def update_gp_service(gp_id: int, data: GPItemUpdate, modified_by: str) -> dict:
    try:
        update_data = data.dict(exclude_unset=True)
        logger.info(
            "Updating GPItems with ID: %s, data: %s, modified_by: %s",
            gp_id,
            update_data,
            modified_by,
        )

        gp = await MasterGP.get_or_none(id=gp_id, deleted_at=None)
        if not gp:
            logger.warning("GPItems ID %s not found for update", gp_id)
            return GPItemResponseId(message="Data not found", data=None)

        for field, value in update_data.items():
            setattr(gp, field, value)

        logger.info("GPItems updated successfully with ID: %s", gp_id)
        return GPItemResponseId(
            message="GPItems updated successfully", data=GPItemOut.model_validate(gp)
        )

    except Exception as e:
        logger.error("Error updating GPItems: %s", e)
        return GPItemResponseId(message="GP updated successfully", data=None)


async def delete_gp_service(gp_id: int, modified_by: str) -> GPItemResponseId:
    try:
        logger.info("Soft deleting Item with ID: %s", gp_id)

        item = await MasterGP.get_or_none(id=gp_id, deleted_at=None)
        if not item:
            logger.warning("Item ID %s not found for soft delete", gp_id)
            return GPItemResponseId(message="Data not found", data=None)

        item.deleted_at = datetime.now()
        item.modified_by = modified_by
        await item.save()

        logger.info("Item soft deleted successfully with ID: %s", gp_id)
        return GPItemResponseId(
            message="Item soft deleted successfully",
            data=GPItemOut.model_validate(item),
        )

    except Exception as e:
        logger.error("Error soft deleting Item: %s", e)
        return GPItemResponseId(
            message=f"Error soft deleting Item: {str(e)}", data=None
        )

from datetime import datetime

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError

from app.core.logging import logger
from app.model.masterItem.itemModels import Item
from app.pydantic.item.itemsPydantic import (
    ItemCreate,
    ItemOut,
    ItemResponse,
    ItemResponseId,
    ItemUpdate,
)


async def create_item_service(data: ItemCreate, modified_by: str) -> JSONResponse:
    try:

        logger.info("Checking duplicate for Item: %s", data.dict())
        existing_item = await Item.filter(nama=data.nama).exists()

        if existing_item:
            logger.warning("Duplicate Item found: %s", data.nama)
            return JSONResponse(
                content={
                    "message": f"Item with name '{data.nama}' already exists",
                    "data": None,
                },
                status_code=409,
            )

        logger.info("Creating Item with data: %s", data.dict())
        item = await Item.create(**data.dict(), modified_by=modified_by)
        if not item:
            logger.warning("Failed to create Item")
            return JSONResponse(
                content=jsonable_encoder(
                    ItemResponseId(message="Failed to create Item", data=None)
                ),
                status_code=400,
            )

        logger.info("Item created successfully with ID: %s", item.id)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponseId(
                    message="Item created successfully",
                    data=ItemOut.model_validate(item),
                )
            ),
            status_code=201,
        )

    except Exception as e:  # pylint: disable=broad-exception-caught
        logger.exception("Unexpected error creating Item: %s", e)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponseId(message=f"Unexpected error: {e}", data=None)
            ),
            status_code=500,
        )


async def get_all_item_service() -> JSONResponse:
    try:
        logger.info("Fetching all Items")
        items = await Item.filter(deleted_at=None).all()
        if not items:
            logger.warning("Data not found")
            return JSONResponse(
                content=jsonable_encoder(
                    ItemResponse(message="Data not found", data=None)
                ),
                status_code=404,
            )

        logger.info("Items found %d entries", len(items))
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponse(
                    message="Items retrieved successfully",
                    data=[ItemOut.model_validate(item) for item in items],
                )
            ),
            status_code=200,
        )

    except (DoesNotExist, OperationalError) as db_error:
        logger.error("Database error retrieving Items: %s", db_error)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponse(message=f"Database error: {db_error}", data=None)
            ),
            status_code=500,
        )

    except Exception as e:  # pylint: disable=broad-exception-caught
        logger.exception("Unexpected error retrieving Items: %s", e)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponse(message=f"Unexpected error: {e}", data=None)
            ),
            status_code=500,
        )


async def get_item_by_id_service(item_id: int) -> JSONResponse:
    try:
        logger.info("Fetching Item with ID: %s", item_id)
        item = await Item.get_or_none(id=item_id, deleted_at=None)
        if not item:
            logger.warning("Item ID %s not found", item_id)
            return JSONResponse(
                content=ItemResponseId(
                    message="Data not found", data=None
                ).model_dump(),
                status_code=404,
            )

        logger.info("Item retrieved successfully with ID: %s", item_id)
        return JSONResponse(
            content=ItemResponseId(
                message="Item retrieved successfully",
                data=ItemOut.model_validate(item),
            ).model_dump(),
            status_code=200,
        )

    except (DoesNotExist, OperationalError) as db_error:
        logger.error("Database error retrieving Item ID %s: %s", item_id, db_error)
        return JSONResponse(
            content=ItemResponseId(
                message=f"Database error: {db_error}", data=None
            ).model_dump(),
            status_code=500,
        )


async def update_item_service(
    item_id: int, data: ItemUpdate, modified_by: str
) -> JSONResponse:
    try:
        update_data = data.dict(exclude_unset=True)
        logger.info(
            "Updating Item with ID: %s, data: %s, modified_by: %s",
            item_id,
            update_data,
            modified_by,
        )

        item = await Item.get_or_none(id=item_id, deleted_at=None)
        if not item:
            logger.warning("Item ID %s not found for update", item_id)
            return JSONResponse(
                content=jsonable_encoder(
                    ItemResponseId(message="Data not found", data=None)
                ),
                status_code=404,
            )

        for field, value in update_data.items():
            setattr(item, field, value)

        await item.save()

        logger.info("Item updated successfully with ID: %s", item_id)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponseId(
                    message="Item updated successfully",
                    data=ItemOut.model_validate(item),
                )
            ),
            status_code=200,
        )

    except (IntegrityError, OperationalError) as db_error:
        logger.error("Database error updating Item: %s", db_error)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponseId(message=f"Database error: {db_error}", data=None)
            ),
            status_code=500,
        )

    except Exception as e:  # pylint: disable=broad-exception-caught
        logger.exception("Unexpected error updating Item: %s", e)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponseId(message=f"Unexpected error: {e}", data=None)
            ),
            status_code=500,
        )


async def delete_item_service(item_id: int, modified_by: str) -> JSONResponse:
    try:
        logger.info("Soft deleting Item with ID: %s", item_id)

        item = await Item.get_or_none(id=item_id, deleted_at=None)
        if not item:
            logger.warning("Item ID %s not found for soft delete", item_id)
            return JSONResponse(
                content=jsonable_encoder(
                    ItemResponseId(message="Data not found", data=None)
                ),
                status_code=404,
            )

        item.deleted_at = datetime.now()
        item.modified_by = modified_by
        await item.save()

        logger.info("Item soft deleted successfully with ID: %s", item_id)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponseId(
                    message="Item soft deleted successfully",
                    data=ItemOut.model_validate(item),
                )
            ),
            status_code=200,
        )

    except (DoesNotExist, OperationalError, IntegrityError) as db_error:
        logger.error("Database error soft deleting Item: %s", db_error)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponseId(message=f"Database error: {db_error}", data=None)
            ),
            status_code=500,
        )
    except Exception as e:  # pylint: disable=broad-exception-caught
        logger.exception("Unexpected error soft deleting Item: %s", e)
        return JSONResponse(
            content=jsonable_encoder(
                ItemResponseId(message=f"Unexpected error: {e}", data=None)
            ),
            status_code=500,
        )

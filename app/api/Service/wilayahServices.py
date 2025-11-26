from datetime import datetime

from tortoise.exceptions import IntegrityError

from app.core.logging import logger
from app.model.masterModel.rolesModel import Wilayah
from app.pydantic.area.wilayahPydantic import (
    WilayahCreate,
    WilayahOut,
    WilayahResponse,
    WilayahResponseId,
    WilayahUpdate,
)


async def create_wilayah_service(
    data: WilayahCreate, modified_by: str
) -> WilayahResponseId:
    try:
        logger.info("Create Wilayah with data: %s", data.dict())
        wilayah = await Wilayah.create(**data.dict(), modified_by=modified_by)
        if not wilayah:
            logger.warning("Failed to created Wilayah")
            return WilayahResponseId(message="Failed to created Wilayah", data=None)

        logger.info("Wilayah created successfully with ID: %s", wilayah.id)
        return WilayahResponseId(
            message="Wilayah created successfully",
            data=WilayahOut.model_validate(wilayah),
        )

    except IntegrityError:
        return WilayahResponseId(
            message=f"Status with name '{data.wilayah}' already exists", data=None
        )

    except Exception as e:
        logger.error("Error creating Wilayah: %s", e)
        return WilayahResponseId(message="Wilayah created succesfully", data=None)


async def get_all_wilayah_service() -> WilayahResponseId:
    try:
        logger.info("Fetching all Wilayah")
        wilayah = await Wilayah.filter(deleted_at=None).all()
        if not wilayah:
            logger.warning("Data not found")
            return WilayahResponse(message="Data not found", data=None)

        logger.info("Wilayah found %d entries", len(wilayah))
        return WilayahResponse(
            message="Wilayah retrieved successfully",
            data=[WilayahOut.model_validate(item) for item in wilayah],
        )

    except Exception as e:
        logger.error("Error retireving Wilayah: %s", e)
        return WilayahResponse(message=f"Error retrieving Wilayah: {str(e)}", data=None)


async def get_wilayah_by_id_service(wilayah_id: int) -> WilayahResponseId:
    try:
        logger.info("Fetching Wilayah ID: %s", wilayah_id)
        wilayah = await Wilayah.get_or_none(id=wilayah_id, deleted_at=None)
        if not wilayah:
            logger.warning("Wilayah ID %s not found", wilayah_id)
            return WilayahResponseId(message="Data not found", data=None)

        logger.info("Wilayah retrieved successfully with ID: %s", wilayah_id)
        return WilayahResponseId(
            message="Wilayah retrieved successfully",
            data=WilayahOut.model_validate(wilayah),
        )

    except Exception as e:
        logger.error("Error retrieving Wilayah: %s", e)
        return WilayahResponseId(
            message=f"Error retrieving Wilayah: {str(e)}", data=None
        )


async def update_wilayah_service(
    wilayah_id: int, data: WilayahUpdate, modified_by: str
) -> dict:
    try:
        update_data = data.dict(exclude_unset=True)
        logger.info(
            "Updating Wilayah with ID: %s, data: %s, modifified_by: %s",
            wilayah_id,
            update_data,
            modified_by,
        )

        wilayah = await Wilayah.get_or_none(id=wilayah_id, deleted_at=None)
        if not wilayah:
            logger.warning("Item ID %s not found for update", wilayah_id)
            return WilayahResponseId(message="Data not found", data=None)

        for field, value in update_data.items():
            setattr(wilayah, field, value)

        logger.info("Wilayah updated successfully with ID: %s", wilayah_id)
        return WilayahResponseId(
            message="Wilayah updated successfully",
            data=WilayahOut.model_validate(wilayah),
        )

    except Exception as e:
        logger.error("Error updating Wilayah: %s", e)
        return WilayahResponseId(message=f"Error updating Wilayah: {str(e)}", data=None)


async def delete_wilayah_service(
    wilayah_id: int, modified_by: str
) -> WilayahResponseId:
    try:
        logger.info("Soft deleting Wilayah with ID: %s", wilayah_id)

        wilayah = await Wilayah.get_or_none(id=wilayah_id, deleted_at=None)
        if not wilayah:
            logger.warning("Wilayah ID %s not found for soft delete", wilayah_id)
            return WilayahResponseId(message="Data not found", data=None)

        wilayah.deleted_at = datetime.now()
        wilayah.modified_by = modified_by
        await wilayah.save()

        logger.info("Wilayah soft deleted successfully with ID: %s", wilayah_id)
        return WilayahResponseId(
            message="Wilayah soft deleted successfully",
            data=WilayahOut.model_validate(wilayah),
        )

    except Exception as e:
        logger.error("Error soft deleting Wilayah: %s", e)
        return WilayahResponseId(
            message=f"Error soft deleting Wilayah: {str(e)}", data=None
        )

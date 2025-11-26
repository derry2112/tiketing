from datetime import datetime

from fastapi.responses import JSONResponse

from app.core.logging import logger
from app.model.masterItem.itemModels import Satuan
from app.pydantic.item.satuanPydantic import (
    SatuanCreate,
    SatuanOut,
    SatuanResponse,
    SatuanResponseId,
    SatuanUpdate,
)


async def create_satuan_service(data: SatuanCreate, modified_by: str) -> JSONResponse:
    try:

        logger.info("Checking duplicate for Satuan: %s", data.dict())
        existing_satuan = await Satuan.filter(nama=data.nama).exists()

        if existing_satuan:
            logger.warning("Duplicate Satuan found: %s", data.nama)
            return JSONResponse(
                content={
                    "message": f"Satuan with name '{data.nama}' already exists",
                    "data": None,
                },
                status_code=409,
            )

        logger.info("Creating Satuan with data: %s", data.dict())
        satuan = await Satuan.create(**data.dict(), modified_by=modified_by)
        if not satuan:
            logger.warning("Failed to create Satuan")
            return JSONResponse(
                content={
                    "message": "Failed to create Satuan",
                    "data": None,
                },
                status_code=400,
            )

        logger.info("Satuan created successfully with ID: %s", satuan.id)
        return JSONResponse(
            content={
                "message": "Satuan created successfully",
                "data": SatuanOut.model_validate(satuan).model_dump(mode="json"),
            },
            status_code=201,
        )

    except Exception as e:
        logger.error("Error creating Satuan: %s", e)
        return JSONResponse(
            content={
                "message": f"Error creating Satuan: {str(e)}",
                "data": None,
            },
            status_code=500,
        )


async def get_all_satuan_service() -> SatuanResponse:
    try:
        logger.info("Fetching all items")
        satuan = await Satuan.filter(deleted_at=None)
        if not satuan:
            logger.warning("Data not found")
            return SatuanResponse(message="Data not found", data=None)

        logger.info("Satuan found %d entries", len(satuan))
        return SatuanResponse(
            message="Satuan retrieved successfully",
            data=[SatuanOut.model_validate(satuan) for satuan in satuan],
        )
    except Exception as e:
        logger.error("Error retrieving Satuan: %s", e)
        return SatuanResponse(message=f"Error retrieving Satuan: {str(e)}", data=None)


async def get_satuan_by_id_service(satuan_id: id) -> SatuanResponseId:
    try:
        logger.info("Fetching Satuan with Id: %s", satuan_id)
        satuan = await Satuan.get_or_none(id=satuan_id, delete_at=None)

        if not satuan:
            logger.warning("Satuan ID %s not found", satuan_id)
            return SatuanResponseId(message="Data not found", data=None)

        logger.info("Satuan retrievied successfully with ID: %s", satuan_id)
        return SatuanResponseId(
            message="Satuan retrievied successsfully",
            data=SatuanOut.model_validate(satuan),
        )

    except Exception as e:
        logger.error("Error retrieving Satuan: %s", e)
        return SatuanResponseId(message=f"Error retrieving Satuan: {str(e)}", data=None)


async def update_satuan_service(
    satuan_id: int, data: SatuanUpdate, modified_by: str
) -> dict:
    try:
        update_data = data.dict(exclude_unset=True)
        logger.info(
            "Updating Item with ID: %s, data: %s, modified_by: %s",
            satuan_id,
            update_data,
            modified_by,
        )

        satuan = await Satuan.get_or_none(id=satuan_id, deleted_at=None)
        if not satuan:
            logger.warning("satuan ID %s not found for update", satuan_id)
            return SatuanResponseId(message="Data not found", data=None)

        for field, value in update_data.items():
            setattr(satuan, field, value)

        await satuan.save()

        logger.info("satuan updated successfully with ID: %s", satuan_id)
        return SatuanResponseId(
            message="satuan updated successfully", data=SatuanOut.model_validate(satuan)
        )

    except Exception as e:
        logger.error("Error updating Satuan: %s", e)
        return SatuanResponseId(message=f"Error updating Satuan: {str(e)}", data=None)


async def delete_satuan_service(satuan_id: int, modified_by: str) -> SatuanResponseId:
    try:
        logger.info("Soft deleting Satuan with ID: %s", satuan_id)
        satuan = await Satuan.get_or_none(id=satuan_id, deleted_at=None)

        if not satuan:
            logger.warning("Satuan ID %s not found for soft delete", satuan_id)
            return SatuanResponseId(message="Data not found", data=None)

        satuan.deleted_at = datetime.now()
        satuan.modified_by = modified_by
        await satuan.save()

        logger.info("Satuan soft delete successfully with ID: %s", satuan_id)
        return SatuanResponseId(
            message="Satuan soft deleted successfully",
            data=SatuanOut.model_validate(satuan),
        )

    except Exception as e:
        logger.error("Error soft deleting Satuan: %s", e)
        return SatuanResponseId(
            message=f"Error soft deleting Satuan: {str(e)}", data=None
        )

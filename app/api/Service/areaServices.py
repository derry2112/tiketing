from datetime import datetime

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.core.logging import logger
from app.model.masterModel.rolesModel import Area, Wilayah
from app.pydantic.area.areaPydantic import (
    AreaCreate,
    AreaOut,
    AreaResponse,
    AreaResponseId,
    AreaUpdate,
)


async def create_area_service(data: AreaCreate, modified_by: str):
    try:
        logger.info("Checking duplicate for Item: %s", data.dict())
        existing_area = await Area.filter(area_name=data.area_name).exists()

        if existing_area:
            logger.warning("Duplicate Area found: %s", data.area_name)
            return JSONResponse(
                content={
                    "message": f"Area with name '{data.area_name}' already exists",
                    "data": None,
                },
                status_code=409,
            )

        logger.info("Creating Area with data: %s", data.dict())
        area = await Area.create(
            area_name=data.area_name,
            kd_wilayah_id=data.kd_wilayah,
            kd_areas=data.kd_areas,
            modified_by=modified_by,
        )

        if not area:
            logger.warning("Failed to create Area")
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder(
                    AreaResponseId(message="Failed to create Area", data=None)
                ),
            )

        logger.info("Area created successfully with ID: %s", area.id)
        return JSONResponse(
            status_code=201,
            content=jsonable_encoder(
                AreaResponseId(
                    message="Area created successfully",
                    data=AreaOut.model_validate(area),
                )
            ),
        )

    except Exception as e:
        logger.error("Error creating Area: %s", e)
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder(
                AreaResponseId(
                    message=f"Error creating Area: {str(e)}",
                    data=None,
                )
            ),
        )


async def get_all_area_service():
    try:
        logger.info("Fetching all area")
        area = await Area.filter(deleted_at=None).all()
        if not area:
            logger.warning("Data not found")
            return JSONResponse(
                status_code=404,
                content=AreaResponse(
                    message="Data not found",
                    data=None,
                ).model_dump(),
            )

        logger.info("Area found %d entries", len(area))
        return JSONResponse(
            status_code=200,
            content=AreaResponse(
                message="Area retrieved successfully",
                data=[
                    AreaOut.model_validate(a).model_dump(by_alias=True, mode="json")
                    for a in area
                ],
            ).model_dump(mode="json"),
        )

    except Exception as e:
        logger.error("Error retrieving Area: %s", e)
        return JSONResponse(
            status_code=500,
            content=AreaResponse(
                message=f"Error retrieving Area: {str(e)}",
                data=None,
            ).model_dump(),
        )


async def get_area_by_id_service(area_id: int):
    try:
        logger.info("Fetching Area with ID: %s", area_id)
        area = await Area.get_or_none(id=area_id, deleted_at=None)
        if not area:
            logger.warning("Area ID %s not found", area_id)
            return JSONResponse(
                status_code=404,
                content=AreaResponseId(
                    message="Data not found",
                    data=None,
                ).model_dump(),
            )

        logger.info("Area retrieved successfully with ID: %s", area_id)
        return JSONResponse(
            status_code=200,
            content=AreaResponseId(
                message="Area retrieved successfully",
                data=AreaOut.model_validate(area).model_dump(mode="json"),
            ).model_dump(mode="json"),
        )

    except Exception as e:
        logger.error("Error retrieving Area: %s", e)
        return JSONResponse(
            status_code=500,
            content=AreaResponseId(
                message=f"Error retrieving Area: {str(e)}",
                data=None,
            ).model_dump(),
        )


async def update_area_service(area_id: int, data: AreaUpdate, modified_by: str):
    try:
        update_data = data.dict(exclude_unset=True)
        logger.info(
            "Updating Area with ID: %s, data: %s, modified_by: %s",
            area_id,
            data,
            modified_by,
        )

        area = await Area.get_or_none(id=area_id, deleted_at=None)
        if not area:
            logger.warning("Area ID %s not found for update", area_id)
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder(
                    AreaResponseId(
                        message="Data not found",
                        data=None,
                    )
                ),
            )

        for field, value in update_data.items():
            if field == "kd_wilayah":
                wilayah = await Wilayah.get_or_none(id=value)
                if not wilayah:
                    return JSONResponse(
                        status_code=404,
                        content=jsonable_encoder(
                            AreaResponseId(
                                message="Data Wilayah not found",
                                data=None,
                            )
                        ),
                    )
                setattr(area, field, wilayah)
            else:
                setattr(area, field, value)

        await area.save()

        logger.info("Area updated successfully with ID: %s", area_id)
        return JSONResponse(
            status_code=200,
            content=jsonable_encoder(
                AreaResponseId(
                    message="Area updated successfully",
                    data=AreaOut.model_validate(area),
                )
            ),
        )

    except Exception as e:
        logger.error("Error updating Area: %s", e)
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder(
                AreaResponseId(
                    message=f"Error updating Area: {str(e)}",
                    data=None,
                )
            ),
        )


async def delete_area_service(area_id: int, modified_by: str):
    try:
        logger.info("Soft deleting Area with ID: %s", area_id)
        area = await Area.get_or_none(id=area_id, deleted_at=None)
        if not area:
            logger.warning("Area ID %s not found for soft delete", area_id)
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder(
                    AreaResponseId(
                        message="Data not found",
                        data=None,
                    )
                ),
            )

        area.deleted_at = datetime.now()
        area.modified_by = modified_by
        await area.save()

        logger.info("Area soft deleted successfully with ID: %s", area_id)
        return JSONResponse(
            status_code=200,
            content=jsonable_encoder(
                AreaResponseId(
                    message="Area soft deleted successfully",
                    data=AreaOut.model_validate(area),
                )
            ),
        )

    except Exception as e:
        logger.error("Error soft deleting Area: %s", e)
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder(
                AreaResponseId(
                    message=f"Error soft deleting Area: {str(e)}",
                    data=None,
                )
            ),
        )

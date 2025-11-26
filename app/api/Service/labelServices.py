from datetime import datetime

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from tortoise.exceptions import DoesNotExist, OperationalError, ValidationError

from app.core.logging import logger
from app.model.ticketsModel.ticketModel import Label
from app.pydantic.label.labelsPydantic import (
    LabelCreate,
    LabelOut,
    LabelResponse,
    LabelResponseId,
    LabelUpdate,
)


async def create_label_service(data: LabelCreate, modified_by: str) -> JSONResponse:
    try:

        logger.info("Checking duplicate for Label: %s", data.dict())
        existing_label = await Label.get_or_none(name=data.name)

        if existing_label:
            logger.warning("Duplicate Label found: %s", data.name)
            return JSONResponse(
                content={
                    "message": f"Label with name '{data.name}' already exists",
                    "data": None,
                },
                status_code=409,
            )

        logger.info("Creating Labels with data: %s", data.dict())
        label = await Label.create(
            **data.dict(),
            modified_by=modified_by,
        )
        if not label:
            logger.warning("Failed to create Label")
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder(
                    LabelResponseId(message="Failed to create Label", data=None)
                ),
            )

        logger.info("Label created successfully with ID: %s", label.id)
        return JSONResponse(
            status_code=201,
            content=jsonable_encoder(
                LabelResponseId(
                    message="Label created successfully",
                    data=LabelOut.model_validate(label),
                )
            ),
        )

    # except IntegrityError:
    #     return JSONResponse(
    #         status_code=409,
    #         content=jsonable_encoder(
    #             LabelResponseId(
    #                 message=f"Label with name '{data.name}' already exists",
    #                 data=None,
    #             )
    #         ),
    #     )
    except ValidationError as e:
        logger.error("Validation error: %s", e)
        return JSONResponse(
            status_code=422,
            content=jsonable_encoder(
                LabelResponseId(
                    message=f"Validation error: {str(e)}",
                    data=None,
                )
            ),
        )
    except OperationalError as e:
        logger.error("Database operation failed: %s", e)
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder(
                LabelResponseId(message="Database operation failed", data=None)
            ),
        )
    except Exception as e:
        logger.error("Error creating Label: %s", e)
        return JSONResponse(
            status_code=500,
            content=jsonable_encoder(
                LabelResponseId(
                    message=f"Error creating Label: {str(e)}",
                    data=None,
                )
            ),
        )


async def get_all_label_service() -> JSONResponse:
    try:
        logger.info("Fetching all Labels")
        labels = await Label.filter(deleted_at=None).all()
        if not labels:
            logger.warning("No Labels found")
            return JSONResponse(
                content=LabelResponse(message="Data not found", data=[]).model_dump(
                    mode="json"
                )
            )

        logger.info("Labels found: %d entries", len(labels))
        return JSONResponse(
            content=LabelResponse(
                message="Label retrieved successfully",
                data=[
                    LabelOut.model_validate(u).model_dump(mode="json") for u in labels
                ],
            ).model_dump(mode="json")
        )

    except OperationalError as e:
        logger.error("Database operation failed: %s", e)
        return JSONResponse(
            content=LabelResponse(
                message="Database operation failed", data=None
            ).model_dump(mode="json")
        )
    except Exception as e:
        logger.error("Error retrieving Labels: %s", e)
        return JSONResponse(
            content=LabelResponse(
                message=f"Error retrieving Labels: {str(e)}",
                data=[],
            ).model_dump(mode="json")
        )


async def get_label_by_id_service(label_id: int) -> JSONResponse:
    try:
        logger.info("Fetching Label with ID: %s", label_id)
        label = await Label.get_or_none(id=label_id, deleted_at=None)
        if not label:
            logger.warning("Label ID %s not found", label_id)
            return JSONResponse(
                content=LabelResponseId(message="Data not found", data=None).model_dump(
                    mode="json"
                )
            )

        logger.info("Label retrieved successfully with ID: %s", label_id)
        return JSONResponse(
            content=LabelResponseId(
                message="Label retrieved successfully",
                data=LabelOut.model_validate(label),
            ).model_dump(mode="json")
        )

    except DoesNotExist:
        return JSONResponse(
            content=LabelResponseId(message="Label not found", data=None).model_dump(
                mode="json"
            )
        )
    except Exception as e:
        logger.error("Error retrieving Label: %s", e)
        return JSONResponse(
            content=LabelResponseId(
                message=f"Error retrieving Label: {str(e)}",
                data=None,
            ).model_dump(mode="json")
        )


async def update_label_service(
    label_id: int, data: LabelUpdate, modified_by: str
) -> JSONResponse:
    try:
        updated_data = data.dict(exclude_unset=True)
        logger.info(
            "Updating Label with ID: %s, data: %s, modified_by: %s",
            label_id,
            updated_data,
            modified_by,
        )

        label = await Label.get_or_none(id=label_id, deleted_at=None)
        if not label:
            logger.warning("Label ID %s not found", label_id)
            return JSONResponse(
                content=LabelResponseId(
                    message="Data not found", data=None
                ).model_dump()
            )

        for field, value in updated_data.items():
            setattr(label, field, value)
        await label.save()

        logger.info("Label updated successfully with ID: %s", label_id)
        return JSONResponse(
            content=LabelResponseId(
                message="Label updated successfully",
                data=LabelOut.model_validate(label),
            ).model_dump()
        )

    except ValidationError as e:
        return JSONResponse(
            content=LabelResponseId(
                message=f"Validation error: {str(e)}",
                data=None,
            ).model_dump()
        )
    except Exception as e:
        logger.error("Error updating Label: %s", e)
        return JSONResponse(
            content=LabelResponseId(
                message=f"Error updating Label: {str(e)}",
                data=None,
            ).model_dump()
        )


async def delete_label_service(label_id: int, modified_by: str) -> JSONResponse:
    try:
        logger.info("Soft deleting Label with ID: %s", label_id)
        label = await Label.get_or_none(id=label_id, deleted_at=None)
        if not label:
            logger.warning("Label ID %s not found", label_id)
            return JSONResponse(
                content=LabelResponseId(
                    message="Data not found", data=None
                ).model_dump()
            )

        label.deleted_at = datetime.now()
        label.modified_by = modified_by
        await label.save()

        logger.info("Label soft deleted successfully with ID: %s", label_id)
        return JSONResponse(
            content=LabelResponseId(
                message="Label soft deleted successfully",
                data=LabelOut.model_validate(label),
            ).model_dump()
        )

    except Exception as e:
        logger.error("Error soft deleting Label: %s", e)
        return JSONResponse(
            content=LabelResponseId(
                message=f"Error soft deleting Label: {str(e)}",
                data=None,
            ).model_dump()
        )

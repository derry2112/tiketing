from app.core.logging import logger
from app.model.masterModel.rolesModel import Role
from app.pydantic.user.rolesPydantic import (
    MainRoleOut,
    MainRoleResponse,
    MainRoleResponseId,
    SubRoleOut,
)


async def get_all_main_roles_service() -> MainRoleResponse:
    try:
        logger.info("Fetching all MainRoles with SubRoles")
        main_roles = await Role.all().prefetch_related("sub_roles")

        if not main_roles:
            logger.warning("No MainRoles found")
            return MainRoleResponse(message="No data found", data=[])

        data = []
        for role in main_roles:
            sub_roles_list = [
                SubRoleOut.model_validate(sub) for sub in getattr(role, "sub_roles", [])
            ]
            data.append(
                MainRoleOut.model_validate(
                    {**role.__dict__, "sub_roles": sub_roles_list}
                )
            )

        logger.info("Fetched %d MainRoles", len(data))
        return MainRoleResponse(message="MainRoles retrieved successfully", data=data)

    except Exception as e:
        logger.error("Error fetching MainRoles: %s", e)
        return MainRoleResponse(message=f"Error: {str(e)}", data=[])


async def get_main_role_by_id_service(role_id: int) -> MainRoleResponseId:
    try:
        logger.info("Fetching MainRole by id: %s", role_id)
        role = await Role.get_or_none(id=role_id).prefetch_related("sub_roles")

        if not role:
            logger.warning("MainRole id %s not found", role_id)
            return MainRoleResponseId(message="Data not found", data=None)

        sub_roles_list = [
            SubRoleOut.model_validate(sub) for sub in getattr(role, "sub_roles", [])
        ]

        main_role_data = MainRoleOut.model_validate(
            {**role.__dict__, "sub_roles": sub_roles_list}
        )

        logger.info("Fetched MainRole id %s successfully", role_id)
        return MainRoleResponseId(
            message="MainRole retrieved successfully", data=main_role_data
        )

    except Exception as e:
        logger.error("Error fetching MainRole by id: %s", e)
        return MainRoleResponseId(message=f"Error: {str(e)}", data=None)

from datetime import datetime, timedelta
from typing import List
from zoneinfo import ZoneInfo

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError

from app.api.activity.activityEntity import UserActivityLog
from app.core.logging import logger
from app.model.masterModel.priorityModel import PriorityStatus
from app.model.masterModel.rolesModel import User
from app.model.ticketsModel.ticketModel import Label, Ticket, TicketLabel, TicketPic
from app.pydantic.ticket.assignPicPydantic import (
    AssignPicDetailResponse,
    AssignPicRequest,
    AssignPicsResponse,
)
from app.utils.holidays import timedelta_to_HHMMSS


async def assign_pics_service(
    ticket_id: int,
    users_roles: List[AssignPicRequest],
) -> JSONResponse:
    try:
        ticket = await Ticket.get_or_none(id=ticket_id).prefetch_related("priority")
        if not ticket:
            logger.warning("Ticket with ID: %s", ticket_id)
            return JSONResponse(
                content=AssignPicsResponse(
                    message="Data not found",
                    number_ticket="",
                    priority="",
                    data=[],
                ).dict()
            )

        base_ticket_number = ticket.number_ticket
        current_priority = ticket.priority.status_name if ticket.priority else "Unknown"
        results: List[AssignPicDetailResponse] = []

        count_ticket_pic = await TicketPic.filter(ticket=ticket).count()

        for index, user_role in enumerate(users_roles, start=1):
            user = await User.get_or_none(email=user_role.email).prefetch_related(
                "role", "sub_role"
            )

            if not user:
                msg = f"User with email {user_role.email} not found"
                logger.warning(msg)
                continue

            role = user.role.role_name if user.role else "Tidak ada Role"
            sub_role = (
                user.sub_role.sub_role_name if user.sub_role else "Tidak ada Sub Role"
            )

            ticket_number = f"{base_ticket_number}-{count_ticket_pic + index:02d}"

            new_priority = await PriorityStatus.get_or_none(
                id=user_role.new_priority_id
            )
            if not new_priority:
                msg = f"Priority ID {user_role.new_priority_id} not found"
                logger.warning(msg)
                continue

            label = await Label.get_or_none(id=user_role.label)
            if not label:
                msg = f"Label ID {user_role.label} not found"
                logger.warning(msg)
                continue

            if index == 1:
                now = datetime.now(tz=ZoneInfo("Asia/Jakarta"))
                ticket.priority = new_priority
                ticket.last_assigned = now

                if not ticket.last_response and ticket.created_at:
                    response_duration = now - ticket.created_at
                    if response_duration.total_seconds() < 0:
                        response_duration = timedelta(seconds=0)
                    ticket.response_time = timedelta_to_HHMMSS(response_duration)
                    ticket.last_response = now

                await ticket.save()
                current_priority = new_priority.status_name

            ticket_pic = await TicketPic.create(
                ticket=ticket,
                user=user,
                role=role,
                priority_id=user_role.new_priority_id,
                task_details=user_role.task_details,
                ticket_number=ticket_number,
                updated_at=datetime.utcnow(),
            )
            await TicketLabel.create(ticket_pic=ticket_pic, label=label)

            await UserActivityLog.create(
                user_email=user.email,
                action="assign_pic",
                description=(f"Assigned to ticket #{ticket_number} with role {role}"),
                ticket=ticket,
                ticket_pic=ticket_pic,
            )

            results.append(
                AssignPicDetailResponse(
                    email=user.email,
                    role=role,
                    sub_role=sub_role,
                    task_details=user_role.task_details,
                    ticket_number=ticket_number,
                    priority=new_priority.status_name,
                    label=label.name,
                    updated_at=ticket_pic.updated_at,
                    closed_at=ticket_pic.closed_at,
                    message=(
                        f"User {user.email} ditugaskan ke tiket "
                        f"{ticket_number} dengan role {role}"
                    ),
                )
            )

        return JSONResponse(
            content=jsonable_encoder(
                AssignPicsResponse(
                    message="User berhasil ditugaskan",
                    number_ticket=base_ticket_number,
                    priority=current_priority,
                    data=results,
                )
            )
        )

    except (OperationalError, DoesNotExist, IntegrityError) as db_error:
        logger.error("Database error in assign_pics_service: %s", db_error)
        return JSONResponse(
            content=jsonable_encoder(
                AssignPicsResponse(
                    message=f"Database error: {db_error}",
                    number_ticket="",
                    priority="",
                    data=[],
                )
            )
        )


async def update_ticket_pic_service(
    ticket_pic_id: int,
    data: AssignPicRequest,
) -> JSONResponse:
    try:
        ticket_pic = await TicketPic.get_or_none(id=ticket_pic_id).prefetch_related(
            "ticket", "user"
        )
        if not ticket_pic:
            logger.warning("TicketPic with ID %s not found", ticket_pic_id)
            return JSONResponse(
                content=jsonable_encoder(
                    AssignPicsResponse(
                        message="TicketPic not found",
                        number_ticket="",
                        priority="",
                        data=[],
                    )
                )
            )

        user = await User.get_or_none(email=data.email).prefetch_related(
            "role", "sub_role"
        )
        if not user:
            msg = f"User with email {data.email} not found"
            logger.warning(msg)
            return JSONResponse(
                content=jsonable_encoder(
                    AssignPicsResponse(
                        message=msg,
                        number_ticket=ticket_pic.ticket.number_ticket,
                        priority="",
                        data=[],
                    )
                )
            )

        new_priority = await PriorityStatus.get_or_none(id=data.new_priority_id)
        if not new_priority:
            msg = f"Priority ID {data.new_priority_id} not found"
            logger.warning(msg)
            return JSONResponse(
                content=jsonable_encoder(
                    AssignPicsResponse(
                        message=msg,
                        number_ticket=ticket_pic.ticket.number_ticket,
                        priority="",
                        data=[],
                    )
                )
            )

        label = await Label.get_or_none(id=data.label)
        if not label:
            msg = f"Label ID {data.label} not found"
            logger.warning(msg)
            return JSONResponse(
                content=jsonable_encoder(
                    AssignPicsResponse(
                        message=msg,
                        number_ticket=ticket_pic.ticket.number_ticket,
                        priority="",
                        data=[],
                    )
                )
            )

        ticket_pic.user = user
        ticket_pic.role = user.role.role_name if user.role else "Tidak ada Role"
        ticket_pic.priority_id = data.new_priority_id
        ticket_pic.task_details = data.task_details
        ticket_pic.updated_at = datetime.utcnow()
        await ticket_pic.save()

        await TicketLabel.filter(ticket_pic=ticket_pic).delete()
        await TicketLabel.create(ticket_pic=ticket_pic, label=label)

        await UserActivityLog.create(
            user_email=user.email,
            action="update_pic",
            description=(
                f"Updated assignment for ticket #{ticket_pic.ticket.number_ticket} "
                f"({ticket_pic.ticket_number}) with role {ticket_pic.role}"
            ),
            ticket=ticket_pic.ticket,
            ticket_pic=ticket_pic,
        )

        result = AssignPicDetailResponse(
            email=user.email,
            role=ticket_pic.role,
            sub_role=(
                user.sub_role.sub_role_name if user.sub_role else "Tidak ada Sub Role"
            ),
            task_details=ticket_pic.task_details,
            ticket_number=ticket_pic.ticket_number,
            priority=new_priority.status_name,
            label=label.name,
            updated_at=ticket_pic.updated_at,
            closed_at=ticket_pic.closed_at,
            message=f"TicketPic {ticket_pic.ticket_number} berhasil diperbarui",
        )

        return JSONResponse(
            content=jsonable_encoder(
                AssignPicsResponse(
                    message="TicketPic updated successfully",
                    number_ticket=ticket_pic.ticket.number_ticket,
                    priority=new_priority.status_name,
                    data=[result],
                )
            )
        )

    except (OperationalError, DoesNotExist, IntegrityError) as db_error:
        logger.error("Database error in update_ticket_pic_service: %s", db_error)
        return JSONResponse(
            content=jsonable_encoder(
                AssignPicsResponse(
                    message=f"Database error: {db_error}",
                    number_ticket="",
                    priority="",
                    data=[],
                )
            )
        )

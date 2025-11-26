from datetime import datetime, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi.responses import JSONResponse
from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError

from app.core.logging import logger
from app.model.masterModel.priorityModel import PriorityStatus
from app.model.masterModel.rolesModel import User
from app.model.ticketsModel.ticketModel import Label, Ticket, TicketLabel, TicketPic
from app.pydantic.ticket.ticketPicPydantic import (
    CloseTicketPicResponse,
    TicketPicListResponse,
    TicketPicOut,
    TicketPicResponeOut,
    TicketPicResponse,
    TicketPicUpdate,
)
from app.utils.holidays import timedelta_to_HHMMSS

now = datetime.now(tz=ZoneInfo("Asia/Jakarta"))


def format_datetime(dt) -> Optional[str]:
    if dt:
        return dt.astimezone(ZoneInfo("Asia/Jakarta")).strftime("%Y-%m-%d %H:%M:%S")
    return None


async def get_all_ticket_pics_service(
    user_info: dict,
    skip: int = 0,
    limit: int = 10,
    search: Optional[str] = None,
    order_by: Optional[str] = None,
) -> TicketPicListResponse:
    user_email = user_info["email"] if isinstance(user_info, dict) else user_info
    order_mapping_ticket = {
        "created_at": "created_at",
        "-created_at": "-created_at",
        "updated_at": "updated_at",
        "-updated_at": "-updated_at",
    }
    order_field = order_mapping_ticket.get(order_by, "-updated_at")

    combined: dict[str, dict] = {}
    user_area_cache: dict[int, Optional[str]] = {}

    async def get_area_name(user_id: int, tickets):
        if user_id in user_area_cache:
            return user_area_cache[user_id]

        user_obj = next(
            (p.user for t in tickets for p in t.ticket_pics if p.user_id == user_id),
            None,
        )
        area_name = (
            user_obj.user_areas[0].area.area_name
            if user_obj and user_obj.user_areas and user_obj.user_areas[0].area
            else None
        )
        user_area_cache[user_id] = area_name
        return area_name

    async def serialize_ticket(ticket, pic=None):
        user_id = pic.user_id if pic else None
        role = pic.role if pic else None
        is_closed = pic.is_closed if pic else False
        updated_at = format_datetime(pic.updated_at if pic else ticket.updated_at)
        closed_at = pic.closed_at if pic else ticket.closed_at
        assign = pic.assign if pic else False
        response_time = str(pic.response_time) if pic and pic.response_time else None
        hold_start = pic.hold_start if pic else ticket.hold_start
        hold_end = pic.hold_end if pic else ticket.hold_end
        hold_response = pic.hold_response if pic else ticket.hold_response
        hold_reason = pic.hold_reason if pic else ticket.hold_reason
        last_response = pic.last_response if pic else ticket.last_response
        last_assigned = pic.last_assigned if pic else ticket.last_assigned
        labels = [tl.label.name for tl in pic.ticket_labels] if pic else []

        area_name = await get_area_name(user_id, [ticket]) if pic else None
        if not area_name:
            creator = (
                await User.filter(email=ticket.email)
                .prefetch_related("user_areas__area")
                .first()
            )
            area_name = (
                creator.user_areas[0].area.area_name
                if creator and creator.user_areas and creator.user_areas[0].area
                else None
            )
            if not user_id and creator:
                user_id = creator.id

        priority_id = str(ticket.priority.id) if ticket.priority else None
        priority_level = ticket.priority.status_name if ticket.priority else None
        status = ticket.ticket_status.kategori_name if ticket.ticket_status else None
        if ticket.closed_at:
            status = "closed"

        key = f"{ticket.id}-{pic.id if pic else 'none'}"
        combined[key] = {
            "id": pic.id if pic else ticket.id,
            "ticket_id": ticket.id,
            "title": ticket.title,
            "user_id": user_id,
            "role": role,
            "description": ticket.description,
            "number_ticket": ticket.number_ticket,
            "ticket_status": status,
            "priority_id": priority_id,
            "priority_level": priority_level,
            "ticket_labels": labels,
            "label": labels,
            "area": area_name,
            "is_closed": is_closed,
            "created_at": format_datetime(ticket.created_at),
            "updated_at": updated_at,
            "closed_at": closed_at,
            "assign": assign,
            "response_time": response_time,
            "hold_start": hold_start,
            "hold_end": hold_end,
            "hold_response": hold_response,
            "hold_reason": hold_reason,
            "last_response": last_response,
            "last_assigned": last_assigned,
            "name": ticket.name,
            "location": ticket.location,
            "contact": ticket.contact_number,
            "has_attachment": bool(ticket.attachments),
        }

    pic_query = (
        TicketPic.filter(user__email=user_email)
        .prefetch_related(
            "ticket__ticket_status",
            "ticket__priority",
            "ticket__attachments",
            "ticket_labels__label",
            "ticket__ticket_pics__user__user_areas__area",
        )
        .order_by(order_field)
    )
    if search:
        pic_query = pic_query.filter(ticket__number_ticket__icontains=search)
    pic_results = await pic_query.offset(skip).limit(limit)

    for pic in pic_results:
        await serialize_ticket(pic.ticket, pic)

    created_query = (
        Ticket.filter(email=user_email)
        .prefetch_related(
            "ticket_status",
            "priority",
            "attachments",
            "ticket_pics__ticket_labels__label",
            "ticket_pics__user__user_areas__area",
        )
        .order_by(order_field)
    )
    if search:
        created_query = created_query.filter(number_ticket__icontains=search)
    created_tickets = await created_query.offset(skip).limit(limit)

    for ticket in created_tickets:
        if not ticket.ticket_pics or all(
            pic.user.email != user_email for pic in ticket.ticket_pics
        ):
            await serialize_ticket(ticket)
        for pic in ticket.ticket_pics:
            if pic.user.email == user_email:
                await serialize_ticket(ticket, pic)

    results = list(combined.values())
    results.sort(
        key=lambda x: x["updated_at"] or datetime.min,
        reverse=(order_by == "desc"),
    )

    return TicketPicListResponse(
        message="Success",
        total=len(results),
        tickets=[TicketPicOut(**r) for r in results],
    )


async def update_ticket_pic_response_time_service(
    data: TicketPicResponeOut, email: str
) -> TicketPicResponse:
    try:
        ticket_pic = await TicketPic.get_or_none(id=data.ticket_pic_id)
        if not ticket_pic:
            raise DoesNotExist(f"TicketPic with id={data.ticket_pic_id} not found")

        user = await User.get_or_none(email=email)
        if not user:
            raise DoesNotExist(f"User with email={email} not found")

        ticket_pic.last_response = now

        response_duration = now - ticket_pic.updated_at
        if response_duration.total_seconds() < 0:
            response_duration = timedelta(seconds=0)
        ticket_pic.response_time = timedelta_to_HHMMSS(response_duration)

        ticket_pic.assign = data.assign
        ticket_pic.user_id = user.id

        await ticket_pic.save()

        return TicketPicResponse(
            status="success",
            message="Tiket berhasil diperbarui",
            response_time=ticket_pic.response_time,
            last_response=ticket_pic.last_response,
        )

    except DoesNotExist as e:
        logger.error("DoesNotExist error: %s", e)
        return TicketPicResponse(status="error", message=str(e))

    except IntegrityError as e:
        logger.error("Integrity error: %s", e)
        return TicketPicResponse(status="error", message=f"Integrity error: {str(e)}")

    except OperationalError as e:
        logger.error("Operational error: %s", e)
        return TicketPicResponse(
            status="error", message=f"Database operational error: {str(e)}"
        )

    except Exception as e:
        return TicketPicResponse(status="error", message=f"Unexpected error: {str(e)}")


async def close_ticketpic_service(ticket_pic_id: int) -> CloseTicketPicResponse:
    try:
        pic = await TicketPic.get_or_none(id=ticket_pic_id).prefetch_related("ticket")
        if not pic:
            raise DoesNotExist(f"TicketPic with id={ticket_pic_id} not found")

        if pic.is_closed:
            return CloseTicketPicResponse(
                status="error",
                message=f"TicketPic {ticket_pic_id} already closed",
            )

        # Tutup TicketPic
        pic.is_closed = True
        pic.closed_at = now
        await pic.save()

        logger.info("TicketPic %s closed at %s", ticket_pic_id, now)

        all_closed = (
            await TicketPic.filter(ticket_id=pic.ticket_id, is_closed=False).count()
            == 0
        )
        if all_closed:
            ticket = pic.ticket
            ticket.closed_at = now
            await ticket.save()
            logger.info(
                "All TicketPics closed → Ticket %s closed at %s", ticket.id, now
            )

        return CloseTicketPicResponse(
            status="success",
            message=f"TicketPic {ticket_pic_id} closed successfully",
            closed_at=now,
        )

    except Exception as e:
        logger.exception("Failed to close TicketPic %s", ticket_pic_id)
        return CloseTicketPicResponse(status="error", message=str(e))


async def update_ticket_pic_service(
    ticket_pic_id: int, data: TicketPicUpdate
) -> JSONResponse:
    try:
        logger.info("Updating TicketPic with ID %s", ticket_pic_id)

        ticket_pic = await TicketPic.get_or_none(id=ticket_pic_id).prefetch_related(
            "ticket"
        )

        if not ticket_pic:
            logger.warning("TicketPic with ID %s not found", ticket_pic_id)
            return JSONResponse(
                content=TicketPicResponse(
                    status="error", message="TicketPic not found"
                ).model_dump()
            )

        if data.user_id is not None:
            try:
                user = await User.get(id=data.user_id)
                ticket_pic.user = user
            except DoesNotExist:
                logger.error("User with ID %s not found", data.user_id)
                return JSONResponse(
                    content=TicketPicResponse(
                        status="error", message="User not found"
                    ).model_dump()
                )

        if data.task_details is not None:
            ticket_pic.task_details = data.task_details

        if data.new_priority_id is not None:
            try:
                priority = await PriorityStatus.get(id=data.new_priority_id)
                ticket_pic.priority_id = priority.id
            except DoesNotExist:
                logger.error("Priority with ID %s not found", data.new_priority_id)
                return JSONResponse(
                    content=TicketPicResponse(
                        status="error", message="Priority not found"
                    ).model_dump()
                )

        ticket_pic.updated_at = datetime.now(tz=ZoneInfo("Asia/Jakarta"))
        await ticket_pic.save()

        if data.new_label_id is not None:
            try:
                await Label.get(id=data.new_label_id)
                await TicketLabel.filter(ticket_pic_id=ticket_pic.id).delete()
                await TicketLabel.create(
                    ticket_pic_id=ticket_pic.id,
                    label_id=data.new_label_id,
                )
            except DoesNotExist:
                logger.error("Label with ID %s not found", data.new_label_id)
                return JSONResponse(
                    content=TicketPicResponse(
                        status="error", message="Label not found"
                    ).model_dump()
                )

        logger.info("TicketPic %s updated successfully", ticket_pic_id)
        return JSONResponse(
            content=TicketPicResponse(
                status="success", message="TicketPic updated successfully"
            ).model_dump()
        )

    except IntegrityError as e:
        logger.exception("IntegrityError while updating TicketPic %s", ticket_pic_id)
        return JSONResponse(
            content=TicketPicResponse(
                status="error", message=f"Integrity error: {str(e)}"
            ).model_dump()
        )

    except OperationalError as e:
        logger.exception("OperationalError while updating TicketPic %s", ticket_pic_id)
        return JSONResponse(
            content=TicketPicResponse(
                status="error", message=f"Operational error: {str(e)}"
            ).model_dump()
        )

    except Exception as e:
        logger.exception("Unexpected error while updating TicketPic %s", ticket_pic_id)
        return JSONResponse(
            content=TicketPicResponse(
                status="error", message=f"Unexpected error: {str(e)}"
            ).model_dump()
        )

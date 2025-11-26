import asyncio
from datetime import datetime
from typing import Literal, Optional
from zoneinfo import ZoneInfo

from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError
from tortoise.expressions import Q

from app.core.logging import logger
from app.model.masterModel.kategoriModel import KategoriTiket
from app.model.masterModel.priorityModel import PriorityStatus
from app.model.ticketsModel.ticketModel import Ticket, TicketPic
from app.pydantic.ticket.ticketAdminPydantic import (
    AreaData,
    PicData,
    TicketData,
    TicketsPicResponse,
)
from app.pydantic.ticket.ticketUserPydantic import TicketCloseResponse

now = datetime.now(tz=ZoneInfo("Asia/Jakarta"))

CACHE_EXPIRE = 60  # detik
now = datetime.now(tz=ZoneInfo("Asia/Jakarta"))


async def map_pic(
    pic,
    area_cache: dict,
    priority_map: dict,
    label_id: Optional[int] = None,
    latest_ticket_id: Optional[int] = None,
) -> Optional[PicData]:
    try:

        if latest_ticket_id and pic.ticket_id == latest_ticket_id:
            logger.info(
                "Mapping PIC id=%s untuk Ticket terbaru id=%s, number=%s",
                pic.id,
                pic.ticket_id,
                pic.ticket_number,
            )

        user = pic.user
        if not user:
            logger.warning("PIC id=%s has no user relation loaded", pic.id)
            return None

        if user.id not in area_cache:
            area_cache[user.id] = [
                AreaData(
                    area_name=ar.area.area_name,
                    kd_areas=ar.area.kd_areas,
                    wilayah=ar.area.kd_wilayah.wilayah if ar.area.kd_wilayah else None,
                    kd_wilayah=(
                        ar.area.kd_wilayah.kd_wilayah if ar.area.kd_wilayah else None
                    ),
                    kode=(
                        f"{ar.area.kd_wilayah.kd_wilayah}-{ar.area.kd_areas}"
                        if ar.area.kd_wilayah and ar.area.kd_areas
                        else None
                    ),
                )
                for ar in user.user_areas
            ]
        areas = area_cache[user.id]

        labels = []
        for lbl in pic.ticket_labels:
            if not label_id or lbl.label.id == label_id:
                labels.append(lbl.label.name)
            else:
                logger.info("Skipping label id=%s for PIC id=%s", lbl.label.id, pic.id)
        if label_id and not labels:
            logger.info(
                "PIC id=%s does not have label_id=%s, skipping", pic.id, label_id
            )
            return None

        return PicData(
            id=pic.id,
            name=user.name,
            email=user.email,
            role=pic.role,
            task_details=pic.task_details,
            ticket_number=pic.ticket_number,
            is_closed=pic.is_closed,
            areas=areas,
            response=pic.last_response.isoformat() if pic.last_response else None,
            hold_start=pic.hold_start.isoformat() if pic.hold_start else None,
            hold_end=pic.hold_end.isoformat() if pic.hold_end else None,
            reason=pic.hold_reason,
            priority_pic=priority_map.get(pic.priority_id),
            labels=labels,
        )
    except AttributeError as ae:
        logger.error("AttributeError in map_pic id=%s: %s", pic.id, ae)
        return None
    except Exception as e:
        logger.exception("Failed mapping PIC id=%s: %s", pic.id, e)
        return None


async def map_ticket(
    ticket,
    priority_map: dict,
    label_id: Optional[int] = None,
    latest_ticket_id: Optional[int] = None,
) -> TicketData:
    try:
        # hanya tampilkan log untuk ticket terbaru
        if latest_ticket_id and ticket.id == latest_ticket_id:
            logger.info(
                "Mapping Ticket terbaru id=%s, number=%s",
                ticket.id,
                ticket.number_ticket,
            )

        # cek field penting
        for field in [
            "created_at",
            "updated_at",
            "closed_at",
            "hold_start",
            "hold_end",
        ]:
            if not hasattr(ticket, field):
                logger.warning("Ticket id=%s missing field %s", ticket.id, field)

        area_cache = {}
        pic_list_results = await asyncio.gather(
            *[
                map_pic(pic, area_cache, priority_map, label_id)
                for pic in ticket.ticket_pics
            ]
        )
        pic_list = [p for p in pic_list_results if p]

        return TicketData(
            id=ticket.id,
            title=getattr(ticket, "title", None),
            number_ticket=getattr(ticket, "number_ticket", None),
            name=getattr(ticket, "name", None),
            contact=getattr(ticket, "contact_number", None),
            description=getattr(ticket, "description", None),
            location=getattr(ticket, "location", None),
            priority_main=(
                ticket.priority.status_name
                if ticket.priority
                else priority_map.get(ticket.priority_id)
            ),
            ticket_status=(
                ticket.ticket_status.kategori_name if ticket.ticket_status else None
            ),
            pic=pic_list,
            hold_start=ticket.hold_start.isoformat() if ticket.hold_start else None,
            hold_end=ticket.hold_end.isoformat() if ticket.hold_end else None,
            hold_response=ticket.hold_response,
            hold_reason=ticket.hold_reason,
            created=ticket.created_at.isoformat() if ticket.created_at else None,
            updated=ticket.updated_at.isoformat() if ticket.updated_at else None,
            closed=ticket.closed_at.isoformat() if ticket.closed_at else None,
            has_attachment=bool(ticket.attachments),
        )

    except AttributeError as ae:
        logger.error("AttributeError in map_ticket id=%s: %s", ticket.id, ae)
        raise
    except Exception as e:
        logger.exception("Unexpected error mapping Ticket id=%s: %s", ticket.id, e)
        raise


async def close_ticketuser_service(ticket_id: int) -> TicketCloseResponse:
    try:
        ticket = await Ticket.get(id=ticket_id).prefetch_related("ticket_status")

        if ticket.ticket_status and ticket.ticket_status.kategori_name == "closed":
            logger.warning("Ticket %s is already closed", ticket_id)
            return TicketCloseResponse(
                status="failed",
                message=f"Ticket {ticket_id} is already in status 'closed'",
            )

        await TicketPic.filter(ticket_id=ticket_id, is_closed=False).update(
            is_closed=True, closed_at=now
        )

        closed_status, _ = await KategoriTiket.get_or_create(kategori_name="closed")

        ticket.ticket_status = closed_status
        ticket.closed_at = now
        await ticket.save()

        logger.info("Ticket %s successfully closed", ticket_id)
        return TicketCloseResponse(
            status="success",
            message="Ticket %s and all TicketPics have been successfully closed",
        )

    except DoesNotExist:
        logger.error("Ticket %s not found", ticket_id)
        return TicketCloseResponse(
            status="failed", message=f"Ticket {ticket_id} not found"
        )

    except IntegrityError as e:
        logger.error("IntegrityError when closing ticket %s: ", e)
        return TicketCloseResponse(
            status="failed",
            message="Database integrity error occurred while closing ticket",
        )

    except OperationalError as e:
        logger.error("OperationalError when closing ticket %s: ", e)
        return TicketCloseResponse(
            status="failed",
            message="Database operational error occurred while closing ticket",
        )

    except Exception as e:
        logger.exception("Unexpected error when closing ticket %s: ", e)
        return TicketCloseResponse(
            status="failed", message="Unexpected error occurred while closing ticket"
        )


async def get_all_ticket_userpic_service(
    user_email: str,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
    order_by: Literal["asc", "desc"] = "asc",
    kategori_id: Optional[int] = None,
    label_id: Optional[int] = None,
) -> TicketsPicResponse:
    try:
        logger.info(
            "Fetching related tickets for user_email=%s search=%s "
            "kategori_id=%s label_id=%s skip=%s limit=%s",
            user_email,
            search,
            kategori_id,
            label_id,
            skip,
            limit,
        )

        order_clause = "-updated_at" if order_by == "desc" else "updated_at"

        filters = Q(deleted_at__isnull=True, flag_del=False)

        if kategori_id:
            filters &= Q(ticket_status_id=kategori_id)

        if search:
            filters &= (
                Q(number_ticket__icontains=search)
                | Q(title__icontains=search)
                | Q(description__icontains=search)
            )

        # 🔑 filter tiket yang dibuat user ATAU dia jadi PIC
        filters &= (
            Q(email=user_email)
            | Q(email_pelapor=user_email)
            | Q(ticket_pics__user__email=user_email)
        )

        priorities = await PriorityStatus.all().values("id", "status_name")
        priority_map = {p["id"]: p["status_name"] for p in priorities}

        total_filtered = await Ticket.filter(filters).count()
        tickets = (
            await Ticket.filter(filters)
            .prefetch_related(
                "ticket_pics",
                "ticket_pics__user",
                "ticket_status",
                "priority",
                "attachments",
                "ticket_pics__user__user_areas__area__kd_wilayah",
                "ticket_pics__ticket_labels__label",
            )
            .order_by(order_clause)
            .offset(skip)
            .limit(limit)
        )

        tasks = [map_ticket(t, priority_map, label_id) for t in tickets]
        ticket_list_results = await asyncio.gather(*tasks)
        ticket_list = [t for t in ticket_list_results if t]

        return TicketsPicResponse(
            message="Ticket data retrieved successfully",
            total_tickets=total_filtered,
            skip=skip,
            limit=limit,
            total_pages=(total_filtered // limit)
            + (1 if total_filtered % limit else 0),
            tickets=ticket_list,
        )

    except Exception as e:
        logger.exception("Unexpected error: %s", e)
        return TicketsPicResponse(
            message=f"Unexpected error: {e}",
            total_tickets=0,
            skip=skip,
            limit=limit,
            total_pages=0,
            tickets=[],
        )

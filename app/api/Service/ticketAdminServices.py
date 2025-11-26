import asyncio
from datetime import datetime, timedelta
from typing import List, Literal, Optional
from zoneinfo import ZoneInfo

from tortoise.exceptions import DoesNotExist, OperationalError
from tortoise.expressions import Q
from tortoise.transactions import in_transaction

from app.api.activity.activityEntity import UserActivityLog
from app.core.logging import logger
from app.core.redis import redis_client
from app.model.masterModel.kategoriModel import KategoriTiket
from app.model.masterModel.priorityModel import PriorityStatus
from app.model.ticketsModel.ticketModel import Ticket, TicketPic
from app.pydantic.ticket.ticketAdminPydantic import (
    AreaData,
    PicData,
    TicketAdminStatusOut,
    TicketAdminStatusResponse,
    TicketClosed,
    TicketData,
    TicketHold,
    TicketHoldResponse,
    TicketsPicResponse,
    TicketUnhold,
    TicketUnholdResponse,
)
from app.utils.holidays import timedelta_to_HHMMSS

CACHE_EXPIRE = 60  # detik
BATCH_SIZE = 100
CONCURRENCY_LIMIT = 50
semaphore = asyncio.Semaphore(CONCURRENCY_LIMIT)
now = datetime.now(tz=ZoneInfo("Asia/Jakarta"))


async def map_pic(
    pic, area_cache: dict, priority_map: dict, label_id: Optional[int] = None
) -> Optional[PicData]:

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

    labels = [
        tl.label.name
        for tl in pic.ticket_labels
        if not label_id or tl.label.id == label_id
    ]

    if label_id and not labels:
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


async def map_ticket(
    ticket, priority_map: dict, label_id: Optional[int] = None
) -> TicketData:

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


async def limited_map_ticket(ticket, priority_map, label_id=None):
    async with semaphore:
        return await map_ticket(ticket, priority_map, label_id)


async def get_all_admin_tickets_service(
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
    order_by: Literal["asc", "desc"] = "asc",
    kategori_id: Optional[int] = None,
    label_id: Optional[int] = None,
) -> TicketsPicResponse:
    try:
        base_cache_key = (
            f"admin_tickets:{search}:{kategori_id}:"
            f"{label_id}:{skip}:{limit}:{order_by}"
        )
        order_clause = "-updated_at" if order_by == "desc" else "updated_at"

        # build filters
        filters = Q(deleted_at__isnull=True, flag_del=False)
        if kategori_id:
            filters &= Q(ticket_status_id=kategori_id)
        if search:
            filters &= (
                Q(number_ticket__icontains=search)
                | Q(title__icontains=search)
                | Q(description__icontains=search)
            )

        priorities = await PriorityStatus.all().values("id", "status_name")
        priority_map = {p["id"]: p["status_name"] for p in priorities}

        total_filtered = await Ticket.filter(filters).count()
        all_tickets: List[TicketData] = []

        for batch_start in range(skip, skip + limit, BATCH_SIZE):
            batch_tickets = (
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
                .offset(batch_start)
                .limit(min(BATCH_SIZE, skip + limit - batch_start))
            )

            tasks = [
                limited_map_ticket(t, priority_map, label_id) for t in batch_tickets
            ]
            results = await asyncio.gather(*tasks)
            all_tickets.extend([t for t in results if t])

        total_pages = (total_filtered // limit) + (1 if total_filtered % limit else 0)
        response = TicketsPicResponse(
            message="Ticket data retrieved successfully",
            total_tickets=total_filtered,
            skip=skip,
            limit=limit,
            total_pages=total_pages,
            tickets=all_tickets,
        )

        last_updated = all_tickets[-1].updated if all_tickets else None
        cache_key = f"{base_cache_key}:last_updated:{last_updated}"
        await redis_client.set(cache_key, response.json(), ex=CACHE_EXPIRE)

        return response

    except (OperationalError, DoesNotExist) as db_error:
        logger.error("Database error: %s", db_error)
        return TicketsPicResponse(
            message=f"Database error: {db_error}",
            total_tickets=0,
            skip=skip,
            limit=limit,
            total_pages=0,
            tickets=[],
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


async def close_ticket_admin_service(data: TicketClosed) -> TicketsPicResponse:
    try:
        logger.info("Closing ticket with payload: %s", data.dict())
        closed_tickets_data = []

        priorities = await PriorityStatus.all().values("id", "status_name")
        priority_map = {p["id"]: p["status_name"] for p in priorities}

        async with in_transaction() as conn:
            ticket = None
            mode = None

            if data.ticket_id and data.ticket_pic_id:
                mode = "by_ticket_pic_id"
                ticket_pic = await TicketPic.get_or_none(
                    id=data.ticket_pic_id, ticket_id=data.ticket_id
                ).prefetch_related("ticket", "user")

                if not ticket_pic:
                    return TicketsPicResponse(
                        message="TicketPic not found for given ticket_id",
                        total_tickets=0,
                        skip=0,
                        limit=0,
                        total_pages=0,
                        tickets=[],
                    )

                ticket = ticket_pic.ticket

                if ticket_pic.is_closed:
                    return TicketsPicResponse(
                        message="TicketPic already closed",
                        total_tickets=0,
                        skip=0,
                        limit=0,
                        total_pages=0,
                        tickets=[],
                    )

                ticket_pic.is_closed = True
                ticket_pic.closed_at = now
                await ticket_pic.save(using_db=conn)

                user_email = ticket_pic.user.email if ticket_pic.user else "unknown"
                await UserActivityLog.create(
                    user_email=user_email,
                    action="close_ticket_pic",
                    description=f"User {user_email} closed their assignment on ticket"
                    f"#{ticket.number_ticket}",
                    ticket=ticket,
                    ticket_pic=ticket_pic,
                )

                remaining = await TicketPic.filter(
                    ticket=ticket, is_closed=False
                ).count()
                if remaining == 0:
                    closed_status = await KategoriTiket.get_or_none(
                        kategori_name="closed"
                    )
                    if not closed_status:
                        closed_status = await KategoriTiket.create(
                            kategori_name="closed"
                        )
                    ticket.ticket_status = closed_status
                    ticket.closed_at = now
                    await ticket.save(using_db=conn)

                    await UserActivityLog.create(
                        user_email=user_email,
                        action="close_ticket",
                        description=f"All PICs have closed ticket "
                        f"#{ticket.number_ticket}",
                        ticket=ticket,
                    )

                await redis_client.delete(f"ticket:{ticket.number_ticket}")
                closed_tickets_data.append(ticket)

            elif data.ticket_id and not data.ticket_pic_id:
                mode = "close_all_pics"
                ticket = await Ticket.get_or_none(id=data.ticket_id).prefetch_related(
                    "ticket_pics", "ticket_status"
                )
                if not ticket:
                    return TicketsPicResponse(
                        message="Ticket not found",
                        total_tickets=0,
                        skip=0,
                        limit=0,
                        total_pages=0,
                        tickets=[],
                    )

                await TicketPic.filter(ticket=ticket, is_closed=False).update(
                    is_closed=True, closed_at=now
                )

                closed_status = await KategoriTiket.get_or_none(kategori_name="closed")
                if not closed_status:
                    closed_status = await KategoriTiket.create(kategori_name="closed")

                ticket.ticket_status = closed_status
                ticket.closed_at = now
                await ticket.save(using_db=conn)

                await UserActivityLog.create(
                    user_email="system",
                    action="close_ticket",
                    description=f"Admin closed all PICs for ticket "
                    f"#{ticket.number_ticket}",
                    ticket=ticket,
                )

                await redis_client.delete(f"ticket:{ticket.number_ticket}")
                closed_tickets_data.append(ticket)

            else:
                return TicketsPicResponse(
                    message="Invalid request, must provide ticket_id",
                    total_tickets=0,
                    skip=0,
                    limit=0,
                    total_pages=0,
                    tickets=[],
                )

        tickets_response: List[TicketData] = []
        for t in closed_tickets_data:
            ticket_data = await map_ticket(t, priority_map)
            tickets_response.append(ticket_data)

        return TicketsPicResponse(
            message=f"Ticket processed for closure (mode={mode})",
            total_tickets=len(tickets_response),
            skip=0,
            limit=len(tickets_response),
            total_pages=1,
            tickets=tickets_response,
        )

    except Exception as e:
        logger.exception("Unexpected error: %s", e)
        return TicketsPicResponse(
            message=f"Unexpected error: {e}",
            total_tickets=0,
            skip=0,
            limit=0,
            total_pages=0,
            tickets=[],
        )


async def update_ticket_admin_response_status_service(
    ticket_id: int,
) -> TicketAdminStatusResponse:
    logger.info("Updating ticket admin response status for ticket_id=%s", ticket_id)

    ticket = await Ticket.get_or_none(id=ticket_id)
    if not ticket:
        logger.warning("Ticket id=%s not found", ticket_id)
        return TicketAdminStatusResponse(
            message="Ticket not found",
            data=TicketAdminStatusOut(
                ticket_id=ticket_id,
                ticket_status_id=None,
                last_response=None,
                response_time=None,
            ),
        )

    logger.info(
        "Current ticket status for ticket_id=%s is %s",
        ticket_id,
        ticket.ticket_status_id,
    )

    if ticket.ticket_status_id != 3:
        logger.info("Ticket id=%s status not changed because status != 3", ticket_id)
        return TicketAdminStatusResponse(
            message="Ticket status not changed",
            data=TicketAdminStatusOut(
                ticket_id=ticket.id,
                ticket_status_id=ticket.ticket_status_id,
                last_response=ticket.last_response,
                response_time=ticket.response_time,
            ),
        )

    # Update ticket status
    ticket.ticket_status_id = 2
    if not ticket.title:
        ticket.title = "-"
    logger.info("Ticket id=%s status updated to 2", ticket_id)

    if not ticket.last_response:
        ticket.last_response = now
        response_duration = now - ticket.created_at
        if response_duration.total_seconds() < 0:
            response_duration = timedelta(seconds=0)
        ticket.response_time = timedelta_to_HHMMSS(response_duration)
        logger.info(
            "Ticket id=%s last_response set to %s, response_time=%s",
            ticket_id,
            ticket.last_response,
            ticket.response_time,
        )

    await ticket.save()
    logger.info("Ticket id=%s saved successfully", ticket_id)

    return TicketAdminStatusResponse(
        message="Ticket updated successfully",
        data=TicketAdminStatusOut(
            ticket_id=ticket.id,
            ticket_status_id=ticket.ticket_status_id,
            last_response=ticket.last_response,
            response_time=ticket.response_time,
        ),
    )


async def hold_ticket_admin_service(data: TicketHold) -> TicketHoldResponse:
    async with in_transaction() as conn:
        try:
            # Kondisi 1: hold spesifik ke TicketPic
            if data.ticket_pic_id:
                logger.info("Starting hold for TicketPic id=%s", data.ticket_pic_id)

                ticket_pic = await TicketPic.get(
                    id=data.ticket_pic_id
                ).prefetch_related("ticket")
                ticket = ticket_pic.ticket

                ticket_pic.hold_start = now
                ticket_pic.hold_reason = data.hold_reason
                await ticket_pic.save(using_db=conn)

                logger.info(
                    "TicketPic %s hold set with reason: %s",
                    data.ticket_pic_id,
                    data.hold_reason,
                )

                # Cek apakah semua PIC hold → kalau iya baru hold tiket global
                all_ticket_pics = (
                    await TicketPic.filter(ticket_id=ticket.id).using_db(conn).all()
                )
                if all(pic.hold_start is not None for pic in all_ticket_pics):
                    if not ticket.hold_start:
                        ticket.hold_start = now
                        ticket.hold_reason = data.hold_reason
                        await ticket.save(using_db=conn)
                        logger.info(
                            "Ticket %s hold_start set because all PICs are on hold",
                            ticket.id,
                        )

                return TicketHoldResponse(
                    message="TicketPic hold updated successfully",
                    data=TicketHold(
                        ticket_id=ticket.id,
                        ticket_pic_id=ticket_pic.id,
                        hold_reason=ticket_pic.hold_reason or "",
                    ),
                )

            # Kondisi 2: hold langsung ke Ticket
            elif data.ticket_id:
                logger.info("Starting hold for Ticket id=%s", data.ticket_id)

                ticket = await Ticket.get(id=data.ticket_id)

                ticket.hold_start = now
                ticket.hold_reason = data.hold_reason
                await ticket.save(using_db=conn)

                logger.info(
                    "Ticket %s hold set with reason: %s",
                    ticket.id,
                    data.hold_reason,
                )

                return TicketHoldResponse(
                    message="Ticket hold updated successfully",
                    data=TicketHold(
                        ticket_id=ticket.id,
                        ticket_pic_id=0,
                        hold_reason=ticket.hold_reason or "",
                    ),
                )

            else:
                return TicketHoldResponse(
                    message="Either ticket_id or ticket_pic_id must be provided",
                    data=TicketHold(ticket_id=0, ticket_pic_id=0, hold_reason=""),
                )

        except DoesNotExist:
            logger.warning(
                "Ticket or TicketPic not found (ticket_id=%s, ticket_pic_id=%s)",
                data.ticket_id,
                data.ticket_pic_id,
            )
            return TicketHoldResponse(
                message="Ticket or TicketPic not found",
                data=TicketHold(
                    ticket_id=data.ticket_id or 0,
                    ticket_pic_id=data.ticket_pic_id or 0,
                    hold_reason="",
                ),
            )
        except Exception as e:
            logger.exception(
                "Unexpected error while holding (ticket_id=%s, ticket_pic_id=%s): %s",
                data.ticket_id,
                data.ticket_pic_id,
                e,
            )
            return TicketHoldResponse(
                message=f"Unexpected error: {e}",
                data=TicketHold(
                    ticket_id=data.ticket_id or 0,
                    ticket_pic_id=data.ticket_pic_id or 0,
                    hold_reason="",
                ),
            )


# async def hold_ticket_admin_service(data: TicketHold) -> TicketHoldResponse:
#     async with in_transaction() as conn:
#         try:
#             logger.info("Starting hold for TicketPic id=%s", data.ticket_pic_id)

#             # Ambil TicketPic beserta Ticket terkait
#             ticket_pic = await TicketPic.get(id=data.ticket_pic_id).prefetch_related(
#                 "ticket"
#             )
#             ticket = ticket_pic.ticket

#             # Set hold pada PIC
#             ticket_pic.hold_start = now
#             ticket_pic.hold_reason = data.hold_reason
#             await ticket_pic.save(using_db=conn)
#             logger.info(
#                 "TicketPic %s hold set with reason: %s",
#                 data.ticket_pic_id,
#                 data.hold_reason,
#             )

#             # Cek apakah semua PIC hold
#             all_ticket_pics = (
#                 await TicketPic.filter(ticket_id=ticket.id).using_db(conn).all()
#             )
#             if all(pic.hold_start is not None for pic in all_ticket_pics):
#                 if not ticket.hold_start:
#                     ticket.hold_start = now
#                     ticket.hold_reason = data.hold_reason
#                     await ticket.save(using_db=conn)
#                     logger.info(
#                         "Ticket %s hold_start set because all PICs are on hold",
#                         ticket.id,
#                     )

#             return TicketHoldResponse(
#                 message="TicketPic hold updated successfully",
#                 data=TicketHold(
#                     ticket_pic_id=ticket_pic.id,
#                     hold_reason=ticket_pic.hold_reason or "",
#                 ),
#             )

#         except DoesNotExist:
#             logger.warning("TicketPic with id=%s not found", data.ticket_pic_id)
#             return TicketHoldResponse(
#                 message=f"TicketPic with id {data.ticket_pic_id} not found",
#                 data=TicketHold(ticket_pic_id=data.ticket_pic_id, hold_reason=""),
#             )
#         except Exception as e:
#             logger.exception(
#                 "Unexpected error while holding TicketPic
# %s: %s", data.ticket_pic_id, e
#             )
#             return TicketHoldResponse(
#                 message=f"Unexpected error: {e}",
#                 data=TicketHold(ticket_pic_id=data.ticket_pic_id, hold_reason=""),
# )


async def unhold_ticket_admin_service(
    data: TicketUnhold,
) -> TicketUnholdResponse:
    async with in_transaction() as conn:
        try:
            if data.ticket_pic_id:
                logger.info("Starting unhold for TicketPic id=%s", data.ticket_pic_id)

                ticket_pic = await TicketPic.get(
                    id=data.ticket_pic_id
                ).prefetch_related("ticket")
                ticket = ticket_pic.ticket

                ticket_pic.hold_end = now
                ticket_pic.hold_response = None
                ticket_pic.hold_reason = None
                await ticket_pic.save(using_db=conn)
                logger.info("TicketPic %s unhold set", data.ticket_pic_id)

                active_holds = (
                    await TicketPic.filter(
                        ticket_id=ticket.id,
                        hold_start__not_isnull=True,
                        hold_end__isnull=True,
                    )
                    .exclude(id=data.ticket_pic_id)
                    .using_db(conn)
                    .count()
                )

                if active_holds == 0:
                    ticket.hold_start = None
                    ticket.hold_end = now
                    ticket.hold_response = None
                    ticket.hold_reason = None
                    await ticket.save(using_db=conn)
                    logger.info(
                        "Ticket %s hold cleared because no active PIC holds remain",
                        ticket.id,
                    )

                return TicketUnholdResponse(
                    message="TicketPic unhold updated successfully",
                    data=TicketUnhold(
                        ticket_id=ticket.id,
                        ticket_pic_id=ticket_pic.id,
                    ),
                )

            elif data.ticket_id:
                logger.info("Starting unhold for Ticket id=%s", data.ticket_id)

                ticket = await Ticket.get(id=data.ticket_id)
                ticket.hold_start = None
                ticket.hold_end = now
                ticket.hold_response = None
                ticket.hold_reason = None
                await ticket.save(using_db=conn)

                logger.info("Ticket %s unhold set", ticket.id)

                return TicketUnholdResponse(
                    message="Ticket unhold updated successfully",
                    data=TicketUnhold(ticket_id=ticket.id, ticket_pic_id=0),
                )

            else:
                return TicketUnholdResponse(
                    message="Neither ticket_id nor ticket_pic_id provided",
                    data=TicketUnhold(ticket_id=0, ticket_pic_id=0),
                )

        except DoesNotExist:
            logger.warning(
                "Ticket or TicketPic not found (ticket_id=%s, ticket_pic_id=%s)",
                data.ticket_id,
                data.ticket_pic_id,
            )
            return TicketUnholdResponse(
                message="Ticket or TicketPic not found",
                data=TicketUnhold(
                    ticket_id=data.ticket_id or 0,
                    ticket_pic_id=data.ticket_pic_id or 0,
                ),
            )

        except Exception as e:
            logger.exception(
                "Unexpected error while unholding ticket_id=%s ticket_pic_id=%s: %s",
                data.ticket_id,
                data.ticket_pic_id,
                e,
            )
            return TicketUnholdResponse(
                message=f"Unexpected error: {e}",
                data=TicketUnhold(ticket_pic_id=data.ticket_pic_id or 0),
            )

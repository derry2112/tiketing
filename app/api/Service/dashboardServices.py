from collections import defaultdict
from typing import List, Optional

from fastapi import Depends, HTTPException, status
from tortoise.exceptions import IntegrityError, OperationalError
from tortoise.functions import Avg

from app.api.auth.authMiddleware import get_current_user
from app.core.logging import logger
from app.model.masterModel.rolesModel import User
from app.model.ticketsModel.ticketModel import Ticket, TicketPic, TicketRating
from app.pydantic.dashboard.dashboardPydantic import (
    MonthlyClosedTicketCount,
    MonthlyTicketCount,
    TicketRatingCreate,
    TicketRatingResponse,
    TopTicketCreatorsPerMonth,
    TopUser,
)


async def get_total_active_tickets_created() -> int:
    try:
        return await Ticket.filter(flag_del=False).count()
    except (IntegrityError, OperationalError) as e:
        logger.error("DB error in get_total_active_tickets_created: %s", e)
        return 0


async def get_total_unresolved_tickets() -> int:
    try:
        return await Ticket.filter(closed_at__isnull=True, flag_del=False).count()
    except (IntegrityError, OperationalError) as e:
        logger.error("DB error in get_total_unresolved_tickets: %s", e)
        return 0


async def get_total_resolved_tickets() -> int:
    try:
        return await Ticket.filter(closed_at__not_isnull=True, flag_del=False).count()
    except (IntegrityError, OperationalError) as e:
        logger.error("DB error in get_total_resolved_tickets: %s", e)
        return 0


async def get_monthly_ticket_counts_sorted(
    sort: Optional[str] = None,
) -> List[MonthlyTicketCount]:
    try:
        tickets = await Ticket.filter(flag_del=False).all()
        monthly_counts = defaultdict(int)
        for ticket in tickets:
            month = ticket.created_at.strftime("%Y-%m")
            if sort and month != sort:
                continue
            monthly_counts[month] += 1

        result = [
            MonthlyTicketCount(month=month, total_tickets=count)
            for month, count in sorted(monthly_counts.items(), reverse=True)
        ]
        return result
    except (IntegrityError, OperationalError) as e:
        logger.error("DB error in get_monthly_ticket_counts_sorted: %s", e)
        return []
    except Exception:
        logger.exception("Unexpected error in get_monthly_ticket_counts_sorted")
        return []


async def get_closed_tickets_per_month_sorted(
    sort: Optional[str] = None,
) -> List[MonthlyClosedTicketCount]:
    try:
        tickets = await Ticket.filter(closed_at__not_isnull=True, flag_del=False).all()
        monthly_counts = defaultdict(int)
        for ticket in tickets:
            month = ticket.closed_at.strftime("%Y-%m")
            if sort and month != sort:
                continue
            monthly_counts[month] += 1

        result = [
            MonthlyClosedTicketCount(month=month, total_closed_tickets=count)
            for month, count in sorted(monthly_counts.items(), reverse=True)
        ]
        return result
    except (IntegrityError, OperationalError) as e:
        logger.error("DB error in get_closed_tickets_per_month_sorted: %s", e)
        return []
    except Exception:
        logger.exception("Unexpected error in get_closed_tickets_per_month_sorted")
        return []


async def get_top_ticket_creators_per_month(
    limit: int = 5, search: Optional[str] = None, sort: Optional[str] = None
) -> List[TopTicketCreatorsPerMonth]:
    try:
        tickets = await Ticket.filter(flag_del=False).all()
        count_by_month = defaultdict(lambda: defaultdict(int))

        for ticket in tickets:
            email = ticket.email
            month = ticket.created_at.strftime("%Y-%m")
            if search and search.lower() not in email.lower():
                continue
            if sort and month != sort:
                continue
            count_by_month[month][email] += 1

        result = []
        for month, user_counts in sorted(count_by_month.items(), reverse=True):
            sorted_users = sorted(user_counts.items(), key=lambda x: x[1], reverse=True)
            top_users = sorted_users[:limit]
            result.append(
                TopTicketCreatorsPerMonth(
                    month=month,
                    top_users=[
                        TopUser(email=email, total_tickets=total)
                        for email, total in top_users
                    ],
                )
            )
        return result

    except (IntegrityError, OperationalError) as e:
        logger.error("DB error in get_top_ticket_creators_per_month: %s", e)
        return []
    except Exception:
        logger.exception("Unexpected error in get_top_ticket_creators_per_month")
        return []


async def create_ticket_rating(
    user_email: str, rating_data: TicketRatingCreate
) -> TicketRatingResponse:
    try:
        user = await User.get_or_none(email=user_email)
        if not user:
            logger.warning("User %s not found for rating", user_email)
            raise HTTPException(status_code=404, detail="User not found")

        user_id = user.id
        ticket = None
        ticket_pic = None

        if rating_data.ticket_pic_id:
            ticket_pic = await TicketPic.get_or_none(
                id=rating_data.ticket_pic_id
            ).prefetch_related("ticket")
            if ticket_pic:
                ticket = ticket_pic.ticket
        elif rating_data.ticket_id:
            ticket = await Ticket.get_or_none(id=rating_data.ticket_id)

        if not ticket:
            logger.warning("Ticket not found for rating")
            raise HTTPException(status_code=404, detail="Ticket not found")

        await ticket.fetch_related("ticket_status")
        if ticket.ticket_status.kategori_name.lower() != "closed":
            logger.warning("Ticket %s not closed yet", ticket.id)
            raise HTTPException(status_code=400, detail="Ticket not closed yet")

        existing_rating = await TicketRating.filter(
            user_id=user_id,
            ticket_id=ticket.id,
            ticket_pic_id=ticket_pic.id if ticket_pic else None,
        ).first()

        if existing_rating:
            existing_rating.rating = rating_data.rating
            existing_rating.feedback = rating_data.feedback
            await existing_rating.save()
            rating_obj = existing_rating
            message = "Rating updated successfully."
        else:
            rating_obj = await TicketRating.create(
                user_id=user_id,
                ticket_id=ticket.id,
                ticket_pic_id=ticket_pic.id if ticket_pic else None,
                rating=rating_data.rating,
                feedback=rating_data.feedback,
            )
            message = "Rating submitted successfully."

        avg_result = (
            await TicketRating.filter(ticket_id=ticket.id)
            .annotate(avg=Avg("rating"))
            .values("avg")
        )
        avg_rating = avg_result[0]["avg"] if avg_result else None
        ticket.average_rating = avg_rating
        await ticket.save()

        return TicketRatingResponse(message=message, data=rating_obj)

    except (IntegrityError, OperationalError) as e:
        logger.error("DB error in create_ticket_rating: %s", e)
        return TicketRatingResponse(message="Database error", data=None)
    except Exception as e:
        logger.exception("Unexpected error in create_ticket_rating")
        return TicketRatingResponse(message=str(e), data=None)


async def get_all_ticket_ratings() -> TicketRatingResponse:
    try:
        ratings = await TicketRating.all().prefetch_related(
            "user", "ticket", "ticket_pic"
        )

        if not ratings:
            logger.info("No ratings found")
            return TicketRatingResponse(message="No ratings found", data=None)

        avg_result = (
            await TicketRating.all()
            .annotate(avg=Avg("rating"))
            .group_by("ticket_id")
            .values("ticket_id", "avg")
        )

        avg_map = {row["ticket_id"]: row["avg"] for row in avg_result}

        data = {
            "ratings": ratings,
            "average_per_ticket": avg_map,
        }

        return TicketRatingResponse(message="Success", data=data)

    except (IntegrityError, OperationalError) as e:
        logger.error("DB error in get_all_ticket_ratings: %s", e)
        return TicketRatingResponse(message="Database error", data=None)
    except Exception:
        logger.exception("Unexpected error in get_all_ticket_ratings")
        return TicketRatingResponse(message="Unexpected error", data=None)


async def check_user_rating_complete(user_info: dict = Depends(get_current_user)):
    email = user_info["email"]

    user = await User.get_or_none(email=email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with email {email} not found",
        )

    ticket_count = await Ticket.filter(email=email).count()
    if ticket_count == 0:
        return {"message": "No tickets found", "unrated_tickets": []}

    tickets = await Ticket.filter(email=email).prefetch_related(
        "ratings", "ticket_pics"
    )

    unrated_tickets = []
    for ticket in tickets:
        user_has_rated = any(r.user_id == user.id for r in ticket.ratings)

        if not user_has_rated:
            pic_id = ticket.ticket_pics[0].id if ticket.ticket_pics else None
            unrated_tickets.append(
                {
                    "id": ticket.id,
                    "pic_id": pic_id,
                    "title": ticket.title,
                    "number_ticket": ticket.number_ticket,
                    "created_at": (
                        ticket.created_at.isoformat() if ticket.created_at else None
                    ),
                }
            )

    if unrated_tickets:
        logger.warning("User %s has not given a rating for previous tickets", email)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "message": (
                    "You have not completed the previous rating. "
                    "Please complete it before creating a new ticket."
                ),
                "unrated_tickets": unrated_tickets,
            },
        )

    return {"message": "All previous tickets are rated", "unrated_tickets": []}

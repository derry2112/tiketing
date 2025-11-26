from typing import List, Optional

from fastapi import APIRouter, Depends

from app.api.Service.dashboardServices import (
    create_ticket_rating,
    get_all_ticket_ratings,
    get_closed_tickets_per_month_sorted,
    get_current_user,
    get_monthly_ticket_counts_sorted,
    get_top_ticket_creators_per_month,
    get_total_active_tickets_created,
    get_total_resolved_tickets,
    get_total_unresolved_tickets,
)
from app.pydantic.dashboard.dashboardPydantic import (
    MonthlyClosedTicketCount,
    MonthlyTicketCount,
    TicketRatingCreate,
    TicketRatingResponse,
    TopTicketCreatorsPerMonth,
)

router_dashboard = APIRouter(
    prefix="/dashboard", tags=["Dashboard"], dependencies=[Depends(get_current_user)]
)

# user_info = {"email": "derry.tri@bpkpenaburjakarta.or.id"}


@router_dashboard.get("/total-active")
async def total_active_tickets_endpoint():
    active_ticket = await get_total_active_tickets_created()
    return {"total_active_tickets": active_ticket}


@router_dashboard.get("/total-unresolved")
async def total_unresolved_tickets_endpoint():
    unresolved = await get_total_unresolved_tickets()
    return {"total_unresolved_tickets": unresolved}


@router_dashboard.get("/total-resolved")
async def total_resolved_tickets_endpoint():
    reolved = await get_total_resolved_tickets()
    return {"total_resolved_tickets": reolved}


@router_dashboard.get("/monthly", response_model=List[MonthlyTicketCount])
async def monthly_ticket_counts_endpoint(sort: Optional[str] = None):
    return await get_monthly_ticket_counts_sorted(sort=sort)


@router_dashboard.get("/closed/monthly", response_model=List[MonthlyClosedTicketCount])
async def monthly_closed_ticket_counts_endpoint(sort: Optional[str] = None):
    return await get_closed_tickets_per_month_sorted(sort=sort)


@router_dashboard.get("/top-creators", response_model=List[TopTicketCreatorsPerMonth])
async def top_ticket_creators_endpoint(
    limit: int = 5, search: Optional[str] = None, sort: Optional[str] = None
):
    return await get_top_ticket_creators_per_month(
        limit=limit, search=search, sort=sort
    )


@router_dashboard.post("/tickets/rating", response_model=TicketRatingResponse)
async def submit_ticket_rating_endpoint(
    rating_data: TicketRatingCreate, user_info: dict = Depends(get_current_user)
):
    user_email = user_info["email"]
    return await create_ticket_rating(user_email=user_email, rating_data=rating_data)


@router_dashboard.get("/tickets/ratings", response_model=TicketRatingResponse)
async def fetch_all_ticket_ratings_endpoint():
    return await get_all_ticket_ratings()

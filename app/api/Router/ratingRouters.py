# from typing import List, Optional

# from fastapi import APIRouter, Depends

# from app.api.auth.authMiddleware import get_current_user
# from app.api.Service.ratingServices import (
#     create_ticket_rating_service,
#     get_closed_tickets_per_month_sorted_service,
#     get_monthly_ticket_counts_sorted_service,
#     get_top_ticket_creators_per_month_service,
#     get_total_active_tickets_created_service,
#     get_total_resolved_tickets_service,
#     get_total_unresolved_tickets_service,
# )
# from app.pydantic.rating.ratingPydantic import (
#     MonthlyClosedTicketCount,
#     MonthlyTicketCount,
#     MonthlyTopUsers,
#     TicketRatingCreate,
#     TicketRatingResponse,
# )

# router_rating = APIRouter(
#     prefix="/ticket-rating",
#     tags=["Ticket Rating"],
#     dependencies=[Depends(get_current_user)],
# )


# @router_rating.get("/total-active", response_model=int)
# async def total_active_tickets_endpoint():
#     return await get_total_active_tickets_created_service()


# @router_rating.get("/total-unresolved", response_model=int)
# async def total_unresolved_tickets_endpoint():
#     return await get_total_unresolved_tickets_service()


# @router_rating.get("/total-resolved", response_model=int)
# async def total_resolved_tickets_endpoint():
#     return await get_total_resolved_tickets_service()


# @router_rating.get("/monthly", response_model=List[MonthlyTicketCount])
# async def monthly_ticket_counts_endpoint(sort: Optional[str]):
#     return await get_monthly_ticket_counts_sorted_service(sort)


# @router_rating.get("/monthly-closed", response_model=List[MonthlyClosedTicketCount])
# async def monthly_closed_ticket_counts_endpoint(sort: Optional[str]):
#     return await get_closed_tickets_per_month_sorted_service(sort)


# @router_rating.get("/top-creators", response_model=List[MonthlyTopUsers])
# async def top_ticket_creators_endpoint(
#     limit: int, search: Optional[str], sort: Optional[str]
# ):
#     return await get_top_ticket_creators_per_month_service(limit, search, sort)


# @router_rating.post("/", response_model=TicketRatingResponse)
# async def submit_ticket_rating_endpoint(
#     rating_data: TicketRatingCreate, user_info: dict = Depends(get_current_user)
# ):
#     return await create_ticket_rating_service(user_info["email"], rating_data)

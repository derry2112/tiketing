# from collections import defaultdict
# from typing import List, Optional

# from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError
# from tortoise.functions import Avg

# from app.core.logging import logger
# from app.model.masterModel.rolesModel import User
# from app.model.ticketsModel.ticketModel import Ticket, TicketPic, TicketRating
# from app.pydantic.rating.ratingPydantic import (
#     MonthlyClosedTicketCount,
#     MonthlyTicketCount,
#     MonthlyTopUsers,
#     TicketRatingCreate,
#     TicketRatingData,
#     TicketRatingResponse,
#     TopUserPerMonth,
# )


# async def get_total_active_tickets_created_service() -> int:
#     try:
#         return await Ticket.filter(flag_del=False).count()
#     except OperationalError as e:
#         logger.error("Database operational error: %s", e)
#         return 0


# async def get_total_unresolved_tickets_service() -> int:
#     try:
#         return await Ticket.filter(closed_at__isnull=True, flag_del=False).count()
#     except OperationalError as e:
#         logger.error("Database operational error: %s", e)
#         return 0


# async def get_total_resolved_tickets_service() -> int:
#     try:
#         return await Ticket.filter(closed_at__not_isnull=True, flag_del=False).count()
#     except OperationalError as e:
#         logger.error("Database operational error: %s", e)
#         return 0


# async def get_monthly_ticket_counts_sorted_service(
#     sort: Optional[str] = None,
# ) -> List[MonthlyTicketCount]:
#     try:
#         tickets = await Ticket.filter(flag_del=False).all()
#         logger.info("Fetched %s active tickets", len(tickets))

#         monthly_counts = defaultdict(int)
#         for ticket in tickets:
#             month = ticket.created_at.strftime("%Y-%m")
#             if sort and month != sort:
#                 continue
#             monthly_counts[month] += 1

#         return [
#             MonthlyTicketCount(month=month, total_tickets=count)
#             for month, count in sorted(monthly_counts.items(), reverse=True)
#         ]
#     except OperationalError as e:
#         logger.error("Database operational error: %s", e)
#         return []


# async def get_closed_tickets_per_month_sorted_service(
#     sort: Optional[str] = None,
# ) -> List[MonthlyClosedTicketCount]:
#     try:
#         tickets = await Ticket.filter(
#           closed_at__not_isnull=True, flag_del=False).all()
#         monthly_counts = defaultdict(int)
#         for ticket in tickets:
#             month = ticket.closed_at.strftime("%Y-%m")
#             if sort and month != sort:
#                 continue
#             monthly_counts[month] += 1

#         return [
#             MonthlyClosedTicketCount(month=month, total_closed_tickets=count)
#             for month, count in sorted(monthly_counts.items(), reverse=True)
#         ]
#     except OperationalError as e:
#         logger.error("Database operational error: %s", e)
#         return []


# async def get_top_ticket_creators_per_month_service(
#     limit: int = 5, search: Optional[str] = None, sort: Optional[str] = None
# ) -> List[MonthlyTopUsers]:
#     try:
#         tickets = await Ticket.filter(flag_del=False).all()
#         count_by_month = defaultdict(lambda: defaultdict(int))

#         for ticket in tickets:
#             email = ticket.email
#             month = ticket.created_at.strftime("%Y-%m")
#             if search and search.lower() not in email.lower():
#                 continue
#             if sort and month != sort:
#                 continue
#             count_by_month[month][email] += 1

#         result = []
#         for month, user_counts in sorted(count_by_month.items(), reverse=True):
#             top_users = [
#                 TopUserPerMonth(email=email, total_tickets=total)
#                 for email, total in sorted(
#                     user_counts.items(), key=lambda x: x[1], reverse=True
#                 )[:limit]
#             ]
#             result.append(MonthlyTopUsers(month=month, top_users=top_users))
#         return result
#     except OperationalError as e:
#         logger.error("Database operational error: %s", e)
#         return []


# async def create_ticket_rating_service(
#     user_email: str, rating_data: TicketRatingCreate
# ) -> TicketRatingResponse:
#     try:
#         user = await User.get(email=user_email)
#         user_id = user.id

#         if not rating_data.ticket_id and not rating_data.ticket_pic_id:
#             logger.warning(
#                 "No ticket_id or ticket_pic_id provided by user %s", user_email
#             )
#             return TicketRatingResponse(
#                 message="No ticket_id or ticket_pic_id provided", data=None
#             )

#         ticket = None
#         ticket_pic = None

#         if rating_data.ticket_pic_id:
#             ticket_pic = await TicketPic.get(
#                 id=rating_data.ticket_pic_id
#             ).prefetch_related("ticket")
#             ticket = ticket_pic.ticket
#         elif rating_data.ticket_id:
#             ticket = await Ticket.get(id=rating_data.ticket_id)

#         if ticket.ticket_status.kategori_name.lower() != "closed":
#             return TicketRatingResponse(message="Ticket not closed yet", data=None)

#         existing_rating = await TicketRating.filter(
#             user_id=user_id,
#             ticket_id=ticket.id,
#             ticket_pic_id=ticket_pic.id if ticket_pic else None,
#         ).first()

#         if existing_rating:
#             existing_rating.rating = rating_data.rating
#             existing_rating.feedback = rating_data.feedback
#             await existing_rating.save()
#             rating_obj = existing_rating
#             message = "Rating updated successfully"
#         else:
#             rating_obj = await TicketRating.create(
#                 user_id=user_id,
#                 ticket_id=ticket.id,
#                 ticket_pic_id=ticket_pic.id if ticket_pic else None,
#                 rating=rating_data.rating,
#                 feedback=rating_data.feedback,
#             )
#             message = "Rating submitted successfully"

#         # Update average rating
#         ticket_pic_exists = await TicketPic.filter(ticket_id=ticket.id).exists()
#         if ticket_pic_exists:
#             result = (
#                 await TicketRating.filter(ticket_id=ticket.id)
#                 .annotate(avg=Avg("rating"))
#                 .values("avg")
#             )
#         else:
#             result = (
#                 await TicketRating.filter(ticket_id=ticket.id, ticket_pic_id=None)
#                 .annotate(avg=Avg("rating"))
#                 .values("avg")
#             )
#         ticket.average_rating = result[0]["avg"] if result else None
#         await ticket.save()

#         return TicketRatingResponse(
#             message=message, data=TicketRatingData.from_orm(rating_obj)
#         )

#     except DoesNotExist as e:
#         logger.error("Not found error: %s", e)
#         return TicketRatingResponse(message=str(e), data=None)
#     except (IntegrityError, OperationalError) as e:
#         logger.error("Database error: %s", e)
#         return TicketRatingResponse(message="Database error occurred", data=None)
#     except Exception as e:
#         logger.error("Unexpected error: %s", e)
#         return TicketRatingResponse(message="Unexpected error occurred", data=None)


# async def check_user_rating_complete(user_info: dict = Depends(get_current_user)):
#     email = user_info["email"]

#     ticket_count = await Ticket.filter(email=email).count()
#     if ticket_count == 0:
#         return JSONResponse(
#             status_code=200,
#             content={"message": "No tickets found", "unrated_tickets": []},
#         )

#     tickets = await Ticket.filter(email=email).prefetch_related(
# "ratings", "ticket_pic")

#     unrated_tickets = []
#     for ticket in tickets:
#         # cek apakah user sudah memberi rating
#         user_has_rated = any(r.user_id == user_info["id"] for r in ticket.ratings)
#         if not user_has_rated:
#             pic_id = ticket.ticket_pic[0].id if ticket.ticket_pic else None
#             unrated_tickets.append(
#                 {
#                     "id": ticket.id,
#                     "pic_id": pic_id,
#                     "title": ticket.title,
#                     "number_ticket": ticket.number_ticket,
#                     "created_at": (
#                         ticket.created_at.isoformat() if ticket.created_at else None
#                     ),
#                 }
#             )

#     if unrated_tickets:
#         logger.warning("User %s has not given a rating for previous tickets", email)
#         return JSONResponse(
#             status_code=403,
#             content={
#                 "message": (
#                     "You have not completed the previous rating. "
#                     "Please complete it before creating a new ticket."
#                 ),
#                 "unrated_tickets": unrated_tickets,
#             },
#         )

#     # Semua tiket sudah dirating
#     return JSONResponse(
#         status_code=200,
#         content={"message": "All previous tickets are rated", "unrated_tickets": []},
#     )

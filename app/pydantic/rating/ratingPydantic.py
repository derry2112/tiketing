from datetime import datetime
from typing import List, Optional, Union

from pydantic import BaseModel


class TicketRatingCreate(BaseModel):
    ticket_id: Optional[int] = None
    ticket_pic_id: Optional[int] = None
    rating: int
    feedback: Optional[str] = None


class TicketRatingData(BaseModel):
    id: int
    user_id: int
    ticket_id: int
    ticket_pic_id: Optional[int] = None
    rating: int
    feedback: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TicketRatingResponse(BaseModel):
    message: str
    data: Union[TicketRatingData, None] = None


class TopUserPerMonth(BaseModel):
    email: str
    total_tickets: int


class MonthlyTopUsers(BaseModel):
    month: str
    top_users: List[TopUserPerMonth]


class MonthlyTicketCount(BaseModel):
    month: str
    total_tickets: int


class MonthlyClosedTicketCount(BaseModel):
    month: str
    total_closed_tickets: int


class TicketRatingStatsResponse(BaseModel):
    message: str
    jumlah_ticket_dirating: int
    jumlah_per_rating: List[dict]


class UnratedTicketItem(BaseModel):
    id: int
    pic_id: Optional[int]
    title: str
    number_ticket: str
    created_at: datetime


class UnratedTicketsResponse(BaseModel):
    message: str
    unrated_tickets: List[UnratedTicketItem]

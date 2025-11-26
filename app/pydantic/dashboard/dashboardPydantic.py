from typing import Any, Dict, List, Optional

from pydantic import BaseModel, conint


class TicketRatingCreate(BaseModel):
    ticket_id: Optional[int]
    ticket_pic_id: Optional[int] = None
    rating: conint(ge=1, le=5)
    feedback: Optional[str] = None


class MonthlyTicketCount(BaseModel):
    month: str
    total_tickets: int


class MonthlyClosedTicketCount(BaseModel):
    month: str
    total_closed_tickets: int


class TopUser(BaseModel):
    email: str
    total_tickets: int


class TopTicketCreatorsPerMonth(BaseModel):
    month: str
    top_users: List[TopUser]


class TicketRatingOut(BaseModel):
    id: int
    user_id: int
    ticket_id: Optional[int]
    ticket_pic_id: Optional[int]
    rating: int
    feedback: Optional[str]
    created_at: str


class TicketRatingStats(BaseModel):
    message: str
    jumlah_ticket_dirating: int
    jumlah_per_rating: List[Dict[str, Any]]


class TicketRatingResponse(BaseModel):
    message: str
    data: Optional[TicketRatingOut]

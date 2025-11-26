from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class TicketPicOut(BaseModel):
    id: int
    ticket_id: int
    title: str
    user_id: Optional[int]
    role: Optional[str]
    description: Optional[str]
    number_ticket: str
    ticket_status: Optional[str]
    priority_id: Optional[str]
    priority_level: Optional[str]
    ticket_labels: List[str] = []
    label: List[str] = []
    area: Optional[str]
    is_closed: bool
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    closed_at: Optional[datetime]
    assign: Optional[int] = None
    response_time: Optional[str]
    hold_start: Optional[datetime]
    hold_end: Optional[datetime]
    hold_response: Optional[str] = None
    hold_reason: Optional[str] = None
    last_response: Optional[datetime] = None
    last_assigned: Optional[datetime] = None
    name: Optional[str]
    location: Optional[str]
    contact: Optional[str]
    has_attachment: bool


class TicketPicListResponse(BaseModel):
    message: str
    total: int
    tickets: List[TicketPicOut] = []


class TicketPicResponeOut(BaseModel):
    ticket_pic_id: int
    assign: int
    # email: str


class TicketPicResponse(BaseModel):
    message: str
    status: str
    response_time: Optional[str]
    last_response: Optional[datetime]


class CloseTicketPicResponse(BaseModel):
    message: str
    status: str
    closed_at: Optional[datetime] = None


class TicketPicUpdate(BaseModel):
    user_id: Optional[int] = None
    task_details: Optional[str] = None
    new_priority_id: Optional[int] = None
    new_label_id: Optional[int] = None

    class Config:
        from_attributes = True


class TicketPicUpdateResponse(BaseModel):
    status: str
    message: str

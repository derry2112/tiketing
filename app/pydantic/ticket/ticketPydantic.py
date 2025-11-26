from datetime import datetime
from typing import List, Optional

from fastapi import Form
from pydantic import BaseModel


# ------------------------------
# Request model (pakai Form)
# ------------------------------
class TicketCreateRequest:
    def __init__(
        self,
        title: str = Form(...),
        name: str = Form(...),
        email_pelapor: str = Form(...),
        contact_number: str = Form(...),
        description: str = Form(...),
        location: str = Form(...),
        ticket_status_id: Optional[int] = Form(3),
        priority_id: Optional[int] = Form(3),
        flag_del: bool = Form(False),
    ):
        self.title = title
        self.name = name
        self.email_pelapor = email_pelapor
        self.contact_number = contact_number
        self.description = description
        self.location = location
        self.ticket_status_id = ticket_status_id
        self.priority_id = priority_id
        self.flag_del = flag_del

    class Config:
        from_attributes = True


class TicketAttachmentOut(BaseModel):
    file_url: str


class TicketOut(BaseModel):
    id: int
    title: str
    number_ticket: str
    email: str
    email_pelapor: Optional[str] = None
    contact_number: str
    name: str
    description: str
    location: str
    last_response: Optional[datetime] = None
    last_assigned: Optional[datetime] = None
    ticket_status_id: Optional[int] = None
    priority_id: Optional[int] = None
    item_info_id: Optional[int] = None
    flag_del: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    response_time: Optional[str] = None
    average_rating: Optional[float] = None
    hold_start: Optional[datetime] = None
    hold_end: Optional[datetime] = None
    hold_response: Optional[str] = None
    hold_reason: Optional[str] = None
    attachments: Optional[List[TicketAttachmentOut]] = []

    class Config:
        from_attributes = True


class TicketResponse(BaseModel):
    message: str
    data: Optional[TicketOut] = None

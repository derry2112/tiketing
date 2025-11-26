from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import Form
from pydantic import BaseModel, EmailStr, conint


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
        label: Optional[int] = Form(3),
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
        self.label = label
        self.flag_del = flag_del

    class Config:
        from_attributes = True


class AssignPicRequest(BaseModel):
    email: EmailStr
    task_details: Optional[str]
    new_priority_id: Optional[int]
    label: int


class AssignMultiplePicsRequest(BaseModel):
    users_roles: List[AssignPicRequest]
    new_priority_id: Optional[int]


class CommentCreate(BaseModel):
    number_ticket: str
    content: str
    email: EmailStr
    parent_id: Optional[int] = None


class CommentRead(BaseModel):
    id: int
    number_ticket: str
    content: str
    email: EmailStr
    parent_id: Optional[int]
    created_at: datetime
    like_count: int
    liked_by: List[str] = []
    replies: List["CommentRead"] = []

    class Config:
        from_attributes = True


class ChatMessageCreate(BaseModel):
    sender_id: int
    receiver_id: int
    message: str


class ChatMessageResponse(BaseModel):
    sender_id: int
    receiver_id: int
    message: str
    created_at: str


class TicketAttachmentOut(BaseModel):
    id: int
    file_url: str


class LabelResponse(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


class TicketLabelResponse(BaseModel):
    id: int
    label: LabelResponse

    class Config:
        from_attributes = True


class AreaOut(BaseModel):
    area_name: Optional[str]
    kd_areas: Optional[str]
    wilayah: Optional[str]
    kd_wilayah: Optional[str]
    kode: Optional[str]


class PicOut(BaseModel):
    id: int
    name: Optional[str]
    email: Optional[str]
    role: Optional[str]
    task_details: Optional[str]
    ticket_number: Optional[str]
    is_closed: Optional[bool]
    areas: List[AreaOut]
    assign: Optional[int]
    response_time: Optional[str]
    hold_start: Optional[datetime]
    hold_end: Optional[datetime]
    hold_response: Optional[str]
    hold_reason: Optional[str]
    last_response: Optional[datetime]
    last_assigned: Optional[datetime]


class TicketOut(BaseModel):
    id: int
    number_ticket: Optional[str]
    name: Optional[str]
    contact: Optional[str]
    description: Optional[str]
    location: Optional[str]
    priority: Optional[str]
    ticket_status: Optional[str]
    labels: List[str]
    pic: List[PicOut]
    updated: Optional[datetime]
    closed: Optional[datetime]
    response_time: Optional[timedelta]


class TicketResponse(BaseModel):
    id: int
    number_ticket: str
    email: str
    contact_number: str
    name: str
    description: str
    location: str
    created_at: datetime
    updated_at: datetime
    labels: List[TicketLabelResponse] = []

    class Config:
        from_attributes = True


class PaginatedTicketResponse(BaseModel):
    total_tickets: int
    skip: int
    limit: int
    total_pages: int
    tickets: List[TicketOut]


class HoldStartRequest(BaseModel):
    hold_reason: str


class TicketPicOut(BaseModel):
    id: Optional[int]
    title: Optional[str] = None
    ticket_id: int
    name: str
    location: str
    contact: int
    user_id: Optional[int]
    role: Optional[str]
    description: Optional[str]
    number_ticket: str
    ticket_status: Optional[str]
    priority_id: Optional[str]
    label: Optional[List[str]]
    area: Optional[str]
    is_closed: bool
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime]
    assign: Optional[int]
    response_time: Optional[str]
    hold_start: Optional[datetime]
    hold_end: Optional[datetime]
    hold_response: Optional[str]
    hold_reason: Optional[str]
    last_response: Optional[datetime]
    last_assigned: Optional[datetime]

    class Config:
        from_attributes = True


class TicketRatingCreate(BaseModel):
    ticket_id: Optional[int]
    ticket_pic_id: Optional[int] = None
    rating: conint(ge=1, le=5)
    feedback: Optional[str] = None


class TicketRatingOut(BaseModel):
    id: int
    ticket_id: Optional[int]
    ticket_pic_id: Optional[int] = None
    rating: int
    feedback: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class TicketRatingResponse(BaseModel):
    message: str
    data: TicketRatingOut


class TicketRatingAllResponse(BaseModel):
    message: str
    ratings: List[TicketRatingOut]

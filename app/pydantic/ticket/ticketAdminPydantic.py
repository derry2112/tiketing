from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class AreaData(BaseModel):
    area_name: str
    kd_areas: str
    wilayah: Optional[str] = None
    kd_wilayah: Optional[str] = None
    kode: Optional[str] = None


class PicData(BaseModel):
    id: int
    name: str
    email: str
    role: Optional[str] = None
    task_details: Optional[str] = None
    ticket_number: Optional[str] = None
    is_closed: bool = False
    areas: List[AreaData] = []
    response: Optional[str] = None
    hold_start: Optional[str] = None
    hold_end: Optional[str] = None
    reason: Optional[str] = None
    priority_pic: Optional[str] = None
    labels: List[str] = []


class TicketData(BaseModel):
    id: int
    title: str
    number_ticket: str
    name: str
    contact: str
    description: str
    location: str
    priority_main: Optional[str] = None
    ticket_status: Optional[str] = None
    pic: List[PicData] = []
    hold_start: Optional[str] = None
    hold_end: Optional[str] = None
    hold_response: Optional[str] = None
    hold_reason: Optional[str] = None
    created: Optional[str] = None
    updated: Optional[str] = None
    closed: Optional[str] = None
    has_attachment: bool = False


class TicketsPicResponse(BaseModel):
    message: str
    total_tickets: int
    skip: int
    limit: int
    total_pages: int
    tickets: List[TicketData] = []


class TicketClosed(BaseModel):
    ticket_id: Optional[int] = None
    ticket_pic_id: Optional[int] = None


class TicketAdminStatusOut(BaseModel):
    ticket_id: Optional[int] = None
    ticket_status_id: Optional[int] = None
    last_response: Optional[datetime] = None
    response_time: Optional[str] = None


class TicketAdminStatusResponse(BaseModel):
    message: str
    data: TicketAdminStatusOut


class TicketHold(BaseModel):
    ticket_id: int
    ticket_pic_id: int
    hold_reason: str


class TicketHoldResponse(BaseModel):
    message: str
    data: TicketHold


class TicketUnhold(BaseModel):
    ticket_id: int
    ticket_pic_id: int


class TicketUnholdResponse(BaseModel):
    message: str
    data: TicketUnhold


class AreaOut(BaseModel):
    area_name: str
    kd_areas: str
    wilayah: Optional[str]
    kd_wilayah: Optional[str]
    kode: Optional[str]


class TicketPicOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    task_details: str
    ticket_number: str
    is_closed: bool
    areas: List[AreaOut]
    response: str
    hold_start: str
    hold_end: str
    reason: str
    priority_pic: str
    labels: List[str]


class TicketOut(BaseModel):
    id: int
    title: str
    number_ticket: str
    name: str
    contact: str
    description: str
    location: str
    priority_main: Optional[str]
    ticket_status: Optional[str]
    pic: List[TicketPicOut]
    hold_start: str
    hold_end: str
    hold_response: str
    hold_reason: str
    created: str
    closed: str
    has_attachment: bool


class TicketsResponse(BaseModel):
    message: str
    total_tickets: int
    skip: int
    limit: int
    total_pages: int
    tickets: List[TicketOut]

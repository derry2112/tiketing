from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class AssignPicRequest(BaseModel):
    email: str
    new_priority_id: int
    label: int
    task_details: Optional[str] = None


class AssignPicDetailResponse(BaseModel):
    email: str
    role: str
    sub_role: str
    task_details: Optional[str] = None
    ticket_number: str
    priority: str
    label: str
    updated_at: datetime
    closed_at: Optional[datetime] = None
    message: str


class AssignPicsResponse(BaseModel):
    message: str
    number_ticket: str
    priority: str
    data: List[AssignPicDetailResponse] = []

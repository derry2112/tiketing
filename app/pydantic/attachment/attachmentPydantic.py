from typing import List

from pydantic import BaseModel


class TicketAttachment(BaseModel):
    id: int
    file_url: str


class TicketAttachmentResponse(BaseModel):
    status: str
    message: str
    data: List[TicketAttachment]

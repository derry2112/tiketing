from typing import Optional

from pydantic import BaseModel


class ActivityRequest(BaseModel):
    action: str
    user_email: str
    user_id: Optional[int] = None
    comment_id: Optional[int] = None
    ticket_number: Optional[str] = None
    content: Optional[str] = None
    ticket_pic_id: Optional[int] = None
    ticket_data: Optional[dict] = None
    ticket_id: Optional[int] = None

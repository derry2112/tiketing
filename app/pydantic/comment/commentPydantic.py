from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr


class CommentCreate(BaseModel):
    number_ticket: str
    email: EmailStr
    content: str
    parent_id: Optional[int] = None


class CommentBase(BaseModel):
    status: str
    message: str


class CommentRead(BaseModel):
    id: int
    number_ticket: str
    content: str
    email: EmailStr
    parent_id: Optional[int]
    created_at: datetime
    like_count: int
    liked_by: List[str]
    replies: List["CommentRead"] = []


CommentRead.update_forward_refs()


class CommentActionResponse(CommentBase):
    comment: Optional[CommentRead] = None

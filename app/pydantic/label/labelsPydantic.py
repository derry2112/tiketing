from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class LabelBase(BaseModel):
    name: str


class LabelCreate(LabelBase):
    pass


class LabelUpdate(BaseModel):
    name: Optional[str] = None


class LabelOut(BaseModel):
    id: int
    name: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]
    modified_by: Optional[str]

    class Config:
        from_attributes = True


class LabelResponse(BaseModel):
    message: str
    data: List[LabelOut]


class LabelResponseId(BaseModel):
    message: str
    data: Optional[LabelOut]

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class StatusBase(BaseModel):
    kategori_name: str


class StatusCreate(StatusBase):
    pass


class StatusUpdate(StatusBase):
    pass


class StatusOut(BaseModel):
    id: int
    kategori_name: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]
    modified_by: Optional[str]

    class Config:
        from_attributes = True


class StatusResponse(BaseModel):
    message: str
    data: Optional[List[StatusOut]] = None


class StatusResponseId(BaseModel):
    message: str
    data: Optional[StatusOut]

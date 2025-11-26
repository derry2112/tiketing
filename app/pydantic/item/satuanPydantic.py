from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class SatuanBase(BaseModel):
    nama: str


class SatuanCreate(SatuanBase):
    pass


class SatuanUpdate(SatuanBase):
    pass


class SatuanOut(BaseModel):
    id: int
    nama: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]
    modified_by: Optional[str]

    class Config:
        from_attributes = True


class SatuanResponse(BaseModel):
    message: str
    data: List[SatuanOut]


class SatuanResponseId(BaseModel):
    message: str
    data: Optional[SatuanOut]

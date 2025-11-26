from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class ItemBase(BaseModel):
    nama: str
    qty: int


class ItemCreate(ItemBase):
    pass


class ItemUpdate(ItemBase):
    pass


class ItemOut(BaseModel):
    id: int
    nama: str
    qty: int
    # deleted_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None
    modified_by: Optional[str] = None

    class Config:
        from_attributes = True


class ItemResponse(BaseModel):
    message: str
    data: Optional[List[ItemOut]] = None


class ItemResponseId(BaseModel):
    message: str
    data: Optional[ItemOut]

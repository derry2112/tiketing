from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class WilayahBase(BaseModel):
    wilayah: str
    kd_wilayah: str


class WilayahCreate(WilayahBase):
    pass


class WilayahUpdate(WilayahBase):
    pass


class WilayahOut(BaseModel):
    id: int
    wilayah: str
    kd_wilayah: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None
    modified_by: Optional[str] = None

    class Config:
        from_attributes = True


class WilayahResponse(BaseModel):
    message: str
    data: Optional[List[WilayahOut]]


class WilayahResponseId(BaseModel):
    message: str
    data: Optional[WilayahOut]

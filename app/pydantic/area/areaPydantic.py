from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class AreaBase(BaseModel):
    area_name: str
    kd_wilayah: int
    kd_areas: Optional[str] = None


class AreaCreate(AreaBase):
    pass


class AreaUpdate(AreaBase):
    pass


class AreaOut(BaseModel):
    id: int
    area_name: str
    kd_wilayah: int = Field(validation_alias="kd_wilayah_id")
    kd_areas: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None
    modified_by: Optional[str] = None

    class Config:
        from_attributes = True
        populate_by_name = True


class AreaResponse(BaseModel):
    message: str
    data: Optional[List[AreaOut]] = None


class AreaResponseId(BaseModel):
    message: str
    data: Optional[AreaOut]

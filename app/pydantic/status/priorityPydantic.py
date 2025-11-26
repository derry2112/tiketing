from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class PriorityBase(BaseModel):
    priority: str
    # priority: str = Field(alias="priority", validation_alias="status_name")


class PriorityCreate(PriorityBase):
    pass


class PriorityUpdate(PriorityBase):
    pass


class PriorityOut(BaseModel):
    id: int
    priority: str = Field(validation_alias="status_name")
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]
    modified_by: Optional[str]

    class Config:
        populate_by_name = True
        from_attributes = True


class PriorityResponse(BaseModel):
    message: str
    data: Optional[List[PriorityOut]] = None


class PriorityResponseId(BaseModel):
    message: str
    data: Optional[PriorityOut]

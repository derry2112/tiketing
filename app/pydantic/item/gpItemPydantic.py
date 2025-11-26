from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class GPItemBase(BaseModel):
    item_code: str = Field(validation_alias="item_class_code")
    item_number: str = Field(validation_alias="item_number")
    item_descrip: str = Field(validation_alias="item_description")
    purchasing: str = Field(validation_alias="purchasing_uom")
    jenis: str

    class Config:
        from_attributes = True
        populate_by_name = True


class GPItemCreate(GPItemBase):
    pass


class GPItemUpdate(GPItemBase):
    pass


class GPItemOut(BaseModel):
    id: int
    item_code: Optional[str] = Field(validation_alias="item_class_code")
    item_number: Optional[str] = Field(validation_alias="item_number")
    item_descrip: Optional[str] = Field(validation_alias="item_description")
    purchasing: Optional[str] = Field(validation_alias="purchasing_uom")
    jenis: Optional[str]
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]
    modified_by: Optional[str]

    class Config:
        from_attributes = True
        populate_by_name = True


class GPItemResponse(BaseModel):
    message: str
    data: Optional[List[GPItemOut]] = None


class GPItemResponseId(BaseModel):
    message: str
    data: Optional[GPItemOut]

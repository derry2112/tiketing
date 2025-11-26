from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class SubRoleOut(BaseModel):
    id: int
    role_id: int
    sub_role_name: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    modified_by: Optional[str] = None

    class Config:
        from_attributes = True


class MainRoleOut(BaseModel):
    id: int
    role_name: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    modified_by: Optional[str] = None
    sub_roles: List[SubRoleOut] = []

    class Config:
        from_attributes = True


class MainRoleResponse(BaseModel):
    message: str
    data: List[MainRoleOut]


class MainRoleResponseId(BaseModel):
    message: str
    data: Optional[MainRoleOut] = None

from typing import List, Optional

from pydantic import BaseModel, EmailStr, field_validator

# class UserAreaOut(BaseModel):
#     id: int
#     area_id: int

#     class Config:
#         from_attributes = True


# class UserOut(BaseModel):
#     id: int
#     email: str
#     name: Optional[str] = None
#     role_id: Optional[int] = None
#     sub_role_id: Optional[int] = None
#     created_at: datetime
#     updated_at: datetime
#     deleted_at: Optional[datetime] = None
#     modified_by: Optional[str] = None

#     user_areas: List[UserAreaOut] = []

#     class Config:
#         from_attributes = True


# class UserResponse(BaseModel):
#     message: str
#     data: Optional[List[UserOut]] = None


# class UserResponseId(BaseModel):
#     message: str
#     data: Optional[UserOut]


# class UserAreaCreate(BaseModel):
#     user_id: int
#     area_id: int


# class UserAreaBulkCreate(BaseModel):
#     user_id: int
#     area_ids: List[int]


class UserAreaCreate(BaseModel):
    email: EmailStr
    name: str
    role_id: Optional[int] = None
    sub_role_id: Optional[int] = None
    area_ids: Optional[List[int]] = None


class UserAreaUpdate(BaseModel):
    email: Optional[EmailStr] = None
    name: Optional[str] = None
    role_id: Optional[int] = None
    sub_role_id: Optional[int] = None
    area_ids: Optional[List[int]] = None
    # modified_by: Optional[str] = None

    @field_validator("role_id", "sub_role_id")
    def zero_to_none(cls, v):
        if v == 0:
            return None
        return v


class UserAreaOut(BaseModel):
    id: int
    email: str
    name: Optional[str]
    role: Optional[str]
    sub_role: Optional[str]
    areas: List[dict]
    modified_by: Optional[str]
    updated_at: Optional[str]


class UserResponse(BaseModel):
    status: str = "success"
    message: str
    data: Optional[object] = None

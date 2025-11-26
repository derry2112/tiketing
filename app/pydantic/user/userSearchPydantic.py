from typing import List, Optional

from pydantic import BaseModel, EmailStr


class UserItem(BaseModel):
    email: EmailStr
    # name: str


class UserSearchResponse(BaseModel):
    status: str
    message: str
    data: Optional[List[UserItem]] = None


class UserCreate(BaseModel):
    email: EmailStr
    name: Optional[str] = None
    role_id: Optional[int] = None
    sub_role_id: Optional[int] = None


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    # name: Optional[str]
    role_id: Optional[int]
    sub_role_id: Optional[int]

    class Config:
        orm_mode = True


class CreatedUsersResponse(BaseModel):
    status: str
    message: str
    data: List[UserResponse]

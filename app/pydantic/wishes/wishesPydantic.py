from typing import Optional

from pydantic import BaseModel


class WishCreate(BaseModel):
    nama: Optional[str]
    alamat: Optional[str]
    comment: Optional[str]


class WishRead(BaseModel):
    initials: Optional[str]
    nama: Optional[str]
    alamat: Optional[str]
    comment: Optional[str]

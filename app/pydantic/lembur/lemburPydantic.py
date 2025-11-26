from datetime import date, datetime, time
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel


class LemburBase(BaseModel):
    penerima: str
    perihal: str
    tim_penanggung: Optional[str] = None
    penanggung_jawab: Optional[str] = None
    tembusan: Optional[str] = None
    pekerjaan: str
    waktu_mulai: date
    jam_mulai: time
    waktu_selesai: date
    jam_selesai: time
    area: Optional[str] = None
    tim_it: Optional[str] = None
    number_tiket: str
    file_name: str


class LemburCreate(LemburBase):
    pass


class LemburOut(LemburBase):
    id: int
    qr_url: Optional[str] = None
    file_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderEnum(str, Enum):
    asc = "asc"
    desc = "desc"


class LemburResponse(BaseModel):
    search: Optional[str]
    skip: int
    limit: int
    order: OrderEnum = OrderEnum.desc
    sort_by: str = "-created_at"


class LemburDetailResponse(BaseModel):
    message: str
    data: Optional[LemburOut] = None


class PaginatedLemburResponse(BaseModel):
    total: int
    skip: int
    limit: int
    data: List[LemburOut]
    message: Optional[str] = None

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class PreOrderOut(BaseModel):
    id: int
    penerima: str
    jenis: str
    alamat: str
    nama: str
    jumlah: int
    harga: float
    keterangan: Optional[str] = None
    number_tiket: Optional[str] = None
    file_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PreOrderItemCreate(BaseModel):
    jumlah: int
    number_tiket: Optional[str] = None


class PreOrderCreate(BaseModel):
    penerima: str
    jenis: str
    alamat: str
    nama: str
    harga: float
    keterangan: Optional[str] = None
    items: List[PreOrderItemCreate]
    file_name: str


class PreOrderBatchCreate(BaseModel):
    data: List[PreOrderCreate]


class PreOrderResponse(BaseModel):
    search: Optional[str]
    skip: int
    limit: int
    sort_by: str = "-created_at"


class PreOrderListResponse(BaseModel):
    total: int
    skip: int
    limit: int
    data: List[PreOrderOut]

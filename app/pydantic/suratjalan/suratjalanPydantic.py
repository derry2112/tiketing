from datetime import datetime
from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class SuratJalanCreate(BaseModel):
    number_tiket: str
    pengirim: str
    nama_barang: str
    quantity: int
    unit: str
    keterangan: Optional[str] = ""
    item_id: int
    file_name: str


class SuratJalanOut(BaseModel):
    id: int
    number_tiket: str
    pengirim: str
    nama_barang: str
    quantity: int
    unit: str
    keterangan: Optional[str] = ""
    item_id: int
    uploader_id: int
    nomor: str
    qr_url: str
    file_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class QRCodeOut(BaseModel):
    # url: str
    qr_url: str


class BaseResponse(BaseModel, Generic[T]):
    status: str
    message: str
    data: Optional[List[T]] = None


class SuratJalanResponse(BaseModel):
    skip: int
    limit: int
    search: str
    sort_by: str = "-created_at"

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class MemoBase(BaseModel):
    penerima: str
    penggantian: str
    lokasi: str
    pengirim: str
    barang_baru_id: int
    kode_gp: Optional[str] = None
    nama_barang: str
    barcod: str
    kondisi: str
    satuan: str
    number_tiket: str
    file_name: str


class MemoCreate(MemoBase):
    pass


class MemoOut(BaseModel):
    id: int
    penerima: str
    penggantian: str
    lokasi: str
    pengirim: str
    barang_baru: Optional[str] = None
    kode_gp: str
    nama_barang: str
    barcod: str
    kondisi: str
    satuan: Optional[str] = None
    qr_url: Optional[str]
    number_tiket: str
    file_name: Optional[str] = None
    uploader_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MemoResponse(BaseModel):
    skip: int
    limit: int
    search: str
    sort_by: Optional[str] = "-created_at"


class MemoListResponse(BaseModel):
    message: str
    total: int
    skip: int
    limit: int
    data: List[MemoOut]

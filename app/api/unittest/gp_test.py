from datetime import datetime
from typing import List, Optional

import pytest
from pydantic import BaseModel


# ----- Dummy Schema -----
class GPItemCreate(BaseModel):
    item_code: str
    item_number: str
    item_descrip: str
    purchasing: str
    jenis: str


class GPItemUpdate(BaseModel):
    item_code: Optional[str] = None
    item_number: Optional[str] = None
    item_descrip: Optional[str] = None
    purchasing: Optional[str] = None
    jenis: Optional[str] = None


class GPItemOut(GPItemCreate):
    id: int
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None
    modified_by: Optional[str] = None


class GPItemResponse(BaseModel):
    message: str
    data: Optional[List[GPItemOut]] = None


class GPItemResponseId(BaseModel):
    message: str
    data: Optional[GPItemOut] = None


# ----- Dummy Storage -----
FAKE_DB = {}
COUNTER = 1


# ----- Dummy Services (logic only, no DB) -----
async def create_gp_service(data: GPItemCreate, modified_by: str):
    global COUNTER
    item = GPItemOut(
        id=COUNTER,
        item_code=data.item_code,
        item_number=data.item_number,
        item_descrip=data.item_descrip,
        purchasing=data.purchasing,
        jenis=data.jenis,
        created_at=datetime.now(),
        updated_at=datetime.now(),
        modified_by=modified_by,
    )
    FAKE_DB[COUNTER] = item
    COUNTER += 1
    return GPItemResponseId(message="GPItem created successfully", data=item)


async def get_all_gp_service():
    if not FAKE_DB:
        return GPItemResponse(message="Data not found", data=None)
    return GPItemResponse(
        message="GPItems retrieved successfully", data=list(FAKE_DB.values())
    )


async def get_gp_by_id_service(gp_id: int):
    item = FAKE_DB.get(gp_id)
    if not item:
        return GPItemResponseId(message="Data not found", data=None)
    return GPItemResponseId(
        message="GPItems retrieved successfully",
        data=item,
    )


async def update_gp_service(gp_id: int, data: GPItemUpdate, modified_by: str):
    item = FAKE_DB.get(gp_id)
    if not item:
        return GPItemResponseId(message="Data not found", data=None)
    update_data = data.dict(exclude_unset=True)
    for k, v in update_data.items():
        setattr(item, k, v)
    item.updated_at = datetime.now()
    item.modified_by = modified_by
    FAKE_DB[gp_id] = item
    return GPItemResponseId(message="GPItems updated successfully", data=item)


async def delete_gp_service(gp_id: int, modified_by: str):
    item = FAKE_DB.get(gp_id)
    if not item:
        return GPItemResponseId(message="Data not found", data=None)
    item.deleted_at = datetime.now()
    item.modified_by = modified_by
    return GPItemResponseId(message="Item soft deleted successfully", data=item)


# ----- Pytest Unit Tests -----
@pytest.mark.asyncio
async def test_create_gp_service_success():
    FAKE_DB.clear()
    global COUNTER
    COUNTER = 1
    data = GPItemCreate(
        item_code="C001",
        item_number="1001",
        item_descrip="Laptop ThinkPad",
        purchasing="PCS",
        jenis="Elektronik",
    )
    result = await create_gp_service(data, modified_by="tester@example.com")
    assert result.message == "GPItem created successfully"
    assert result.data.item_descrip == "Laptop ThinkPad"
    assert result.data.id == 1


@pytest.mark.asyncio
async def test_get_all_gp_service_success():
    result = await get_all_gp_service()
    assert result.message == "GPItems retrieved successfully"
    assert len(result.data) == 1


@pytest.mark.asyncio
async def test_get_gp_by_id_service_success():
    result = await get_gp_by_id_service(1)
    assert result.message == "GPItems retrieved successfully"
    assert result.data.item_code == "C001"


@pytest.mark.asyncio
async def test_update_gp_service_success():
    update_data = GPItemUpdate(item_descrip="Laptop ThinkPad X1")
    result = await update_gp_service(1, update_data, modified_by="tester2@example.com")
    assert result.message == "GPItems updated successfully"
    assert result.data.item_descrip == "Laptop ThinkPad X1"


@pytest.mark.asyncio
async def test_update_gp_service_not_found():
    update_data = GPItemUpdate(item_descrip="Mouse")
    result = await update_gp_service(999, update_data, modified_by="tester")
    assert result.message == "Data not found"
    assert result.data is None


@pytest.mark.asyncio
async def test_delete_gp_service_success():
    result = await delete_gp_service(1, modified_by="tester3@example.com")
    assert result.message == "Item soft deleted successfully"
    assert result.data.deleted_at is not None


@pytest.mark.asyncio
async def test_delete_gp_service_not_found():
    result = await delete_gp_service(999, modified_by="tester")
    assert result.message == "Data not found"
    assert result.data is None

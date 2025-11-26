# tests/unit/test_wilayah_services.py
from datetime import datetime

import pytest

from app.pydantic.area.wilayahPydantic import WilayahCreate, WilayahOut, WilayahUpdate

# ==== Dummy storage ====
dummy_wilayah = []
counter = 1


# ==== Dummy services (logic only, no DB) ====
async def create_wilayah_service(data: WilayahCreate, modified_by: str):
    global counter
    new_wilayah = WilayahOut(
        id=counter,
        wilayah=data.wilayah,
        kd_wilayah=data.kd_wilayah,
        created_at=datetime.now(),
        updated_at=datetime.now(),
        deleted_at=None,
        modified_by=modified_by,
    )
    counter += 1
    dummy_wilayah.append(new_wilayah)
    return {"message": "Wilayah created successfully", "data": new_wilayah}


async def get_all_wilayah_service():
    if not dummy_wilayah:
        return {"message": "Data not found", "data": None}
    return {"message": "Wilayah retrieved successfully", "data": dummy_wilayah}


async def get_wilayah_by_id_service(wilayah_id: int):
    for w in dummy_wilayah:
        if w.id == wilayah_id:
            return {"message": "Wilayah retrieved successfully", "data": w}
    return {"message": "Data not found", "data": None}


async def update_wilayah_service(
    wilayah_id: int, data: WilayahUpdate, modified_by: str
):
    for w in dummy_wilayah:
        if w.id == wilayah_id:
            w.wilayah = data.wilayah
            w.kd_wilayah = data.kd_wilayah
            w.updated_at = datetime.now()
            w.modified_by = modified_by
            return {"message": "Wilayah updated successfully", "data": w}
    return {"message": "Data not found", "data": None}


async def delete_wilayah_service(wilayah_id: int, modified_by: str):
    for w in dummy_wilayah:
        if w.id == wilayah_id:
            w.deleted_at = datetime.now()
            w.modified_by = modified_by
            return {"message": "Wilayah soft deleted successfully", "data": w}
    return {"message": "Data not found", "data": None}


# ==== Tests ====
@pytest.mark.asyncio
async def test_create_wilayah_service():
    data = WilayahCreate(wilayah="Jakarta", kd_wilayah="JKT")
    result = await create_wilayah_service(data, "derry@example")
    assert result["message"] == "Wilayah created successfully"
    assert result["data"].wilayah == "Jakarta"


@pytest.mark.asyncio
async def test_get_all_wilayah_service():
    result = await get_all_wilayah_service()
    assert result["message"] == "Wilayah retrieved successfully"
    assert isinstance(result["data"], list)
    assert len(result["data"]) >= 1


@pytest.mark.asyncio
async def test_get_wilayah_by_id_service_found():
    result = await get_wilayah_by_id_service(1)
    assert result["message"] == "Wilayah retrieved successfully"
    assert result["data"].id == 1


@pytest.mark.asyncio
async def test_get_wilayah_by_id_service_not_found():
    result = await get_wilayah_by_id_service(999)
    assert result["message"] == "Data not found"
    assert result["data"] is None


@pytest.mark.asyncio
async def test_update_wilayah_service_found():
    data = WilayahUpdate(wilayah="Bandung", kd_wilayah="BDG")
    result = await update_wilayah_service(1, data, "derry@example")
    assert result["message"] == "Wilayah updated successfully"
    assert result["data"].wilayah == "Bandung"


@pytest.mark.asyncio
async def test_update_wilayah_service_not_found():
    data = WilayahUpdate(wilayah="Surabaya", kd_wilayah="SBY")
    result = await update_wilayah_service(999, data, "derry@example")
    assert result["message"] == "Data not found"
    assert result["data"] is None


@pytest.mark.asyncio
async def test_delete_wilayah_service_found():
    result = await delete_wilayah_service(1, "derry@example")
    assert result["message"] == "Wilayah soft deleted successfully"
    assert result["data"].deleted_at is not None


@pytest.mark.asyncio
async def test_delete_wilayah_service_not_found():
    result = await delete_wilayah_service(999, "derry@example")
    assert result["message"] == "Data not found"
    assert result["data"] is None

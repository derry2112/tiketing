# tests/unit/test_label_services.py
from datetime import datetime

import pytest

from app.pydantic.label.labelsPydantic import LabelCreate, LabelOut, LabelUpdate

# ==== Dummy storage ====
dummy_labels = []
counter = 1


# ==== Dummy services (logic only, no DB) ====
async def create_label_service(data: LabelCreate, modified_by: str):
    global counter
    new_label = LabelOut(
        id=counter,
        name=data.name,
        created_at=datetime.now(),
        updated_at=datetime.now(),
        deleted_at=None,
        modified_by=modified_by,
    )
    counter += 1
    dummy_labels.append(new_label)
    return {"message": "Label created", "data": new_label}


async def get_all_label_service():
    return {"message": "Labels fetched", "data": dummy_labels}


async def get_label_by_id_service(label_id: int):
    for label in dummy_labels:
        if label.id == label_id:
            return {"message": "Label found", "data": label}
    return {"message": "Label not found", "data": None}


async def update_label_service(label_id: int, data: LabelUpdate, modified_by: str):
    for label in dummy_labels:
        if label.id == label_id:
            label.name = data.name or label.name
            label.updated_at = datetime.now()
            label.modified_by = modified_by
            return {"message": "Label updated", "data": label}
    return {"message": "Label not found", "data": None}


async def delete_label_service(label_id: int, modified_by: str):
    for label in dummy_labels:
        if label.id == label_id:
            label.deleted_at = datetime.now()
            label.modified_by = modified_by
            return {"message": "Label deleted", "data": label}
    return {"message": "Label not found", "data": None}


# ==== Tests ====
@pytest.mark.asyncio
async def test_create_label_service():
    data = LabelCreate(name="Urgent")
    result = await create_label_service(data, "derry@example")
    assert result["message"] == "Label created"
    assert result["data"].name == "Urgent"


@pytest.mark.asyncio
async def test_get_all_label_service():
    result = await get_all_label_service()
    assert result["message"] == "Labels fetched"
    assert isinstance(result["data"], list)
    assert len(result["data"]) >= 1


@pytest.mark.asyncio
async def test_get_label_by_id_service_found():
    result = await get_label_by_id_service(1)
    assert result["message"] == "Label found"
    assert result["data"].id == 1


@pytest.mark.asyncio
async def test_get_label_by_id_service_not_found():
    result = await get_label_by_id_service(999)
    assert result["message"] == "Label not found"
    assert result["data"] is None


@pytest.mark.asyncio
async def test_update_label_service_found():
    data = LabelUpdate(name="High Priority")
    result = await update_label_service(1, data, "derry@example")
    assert result["message"] == "Label updated"
    assert result["data"].name == "High Priority"


@pytest.mark.asyncio
async def test_update_label_service_not_found():
    data = LabelUpdate(name="Low Priority")
    result = await update_label_service(999, data, "derry@example")
    assert result["message"] == "Label not found"
    assert result["data"] is None


@pytest.mark.asyncio
async def test_delete_label_service_found():
    result = await delete_label_service(1, "derry@example")
    assert result["message"] == "Label deleted"
    assert result["data"].deleted_at is not None


@pytest.mark.asyncio
async def test_delete_label_service_not_found():
    result = await delete_label_service(999, "derry@example")
    assert result["message"] == "Label not found"
    assert result["data"] is None

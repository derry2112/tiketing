from typing import List, Optional

import pytest
from pydantic import BaseModel


# ==== Dummy Schema ====
class ItemCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: float


class ItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None


class ItemOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float


# ==== Dummy Repository ====
class DummyItemRepo:
    def __init__(self):
        self.items = {}
        self.counter = 1

    async def create(self, data: ItemCreate) -> ItemOut:
        item = ItemOut(id=self.counter, **data.dict())
        self.items[self.counter] = item
        self.counter += 1
        return item

    async def get_all(self) -> List[ItemOut]:
        return list(self.items.values())

    async def get_by_id(self, item_id: int) -> Optional[ItemOut]:
        return self.items.get(item_id)

    async def update(self, item_id: int, data: ItemUpdate) -> Optional[ItemOut]:
        item = self.items.get(item_id)
        if not item:
            return None
        updated_data = item.dict()
        for k, v in data.dict(exclude_unset=True).items():
            updated_data[k] = v
        self.items[item_id] = ItemOut(**updated_data)
        return self.items[item_id]

    async def delete(self, item_id: int) -> bool:
        if item_id in self.items:
            del self.items[item_id]
            return True
        return False


# ==== Dummy Service ====
class ItemService:
    def __init__(self, repo: DummyItemRepo):
        self.repo = repo

    async def create_item(self, data: ItemCreate):
        return await self.repo.create(data)

    async def get_all_items(self):
        return await self.repo.get_all()

    async def get_item_by_id(self, item_id: int):
        return await self.repo.get_by_id(item_id)

    async def update_item(self, item_id: int, data: ItemUpdate):
        return await self.repo.update(item_id, data)

    async def delete_item(self, item_id: int):
        return await self.repo.delete(item_id)


# ==== Fixtures ====
@pytest.fixture
def item_service():
    repo = DummyItemRepo()
    return ItemService(repo)


# ==== Tests ====
@pytest.mark.asyncio
async def test_create_item_service_success(item_service):
    data = ItemCreate(name="Laptop", description="Gaming laptop", price=1500.0)
    item = await item_service.create_item(data)
    assert item.id == 1
    assert item.name == "Laptop"
    assert item.price == 1500.0


@pytest.mark.asyncio
async def test_get_all_item_service_success(item_service):
    await item_service.create_item(ItemCreate(name="Phone", price=800))
    items = await item_service.get_all_items()
    assert len(items) == 1
    assert items[0].name == "Phone"


@pytest.mark.asyncio
async def test_get_item_by_id_service_success(item_service):
    item = await item_service.create_item(ItemCreate(name="Tablet", price=500))
    fetched = await item_service.get_item_by_id(item.id)
    assert fetched.id == item.id
    assert fetched.name == "Tablet"


@pytest.mark.asyncio
async def test_get_item_by_id_service_not_found(item_service):
    fetched = await item_service.get_item_by_id(999)
    assert fetched is None


@pytest.mark.asyncio
async def test_update_item_service_success(item_service):
    item = await item_service.create_item(ItemCreate(name="Mouse", price=50))
    updated = await item_service.update_item(item.id, ItemUpdate(price=75))
    assert updated.price == 75


@pytest.mark.asyncio
async def test_update_item_service_not_found(item_service):
    updated = await item_service.update_item(999, ItemUpdate(price=100))
    assert updated is None


@pytest.mark.asyncio
async def test_delete_item_service_success(item_service):
    item = await item_service.create_item(ItemCreate(name="Keyboard", price=120))
    result = await item_service.delete_item(item.id)
    assert result is True
    fetched = await item_service.get_item_by_id(item.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_delete_item_service_not_found(item_service):
    result = await item_service.delete_item(999)
    assert result is False

from fastapi import APIRouter

from app.api.Service.wishesServices import (
    create_rsvp_service,
    create_wish_service,
    get_all_wishes_service,
    get_yes_count_service,
)
from app.pydantic.wishes.rsvpPydantic import RSVPGuestCreate
from app.pydantic.wishes.wishesPydantic import WishCreate

router_wishes = APIRouter(
    prefix="/wishes",
    tags=["wishes"]
)


@router_wishes.post("/")
async def create_wish(data: WishCreate):
    return await create_wish_service(data)


@router_wishes.get("/")
async def get_all_wishes():
    return await get_all_wishes_service()


@router_wishes.post("/create")
async def create_rsvp(data: RSVPGuestCreate):
    return await create_rsvp_service(data)


@router_wishes.get("/count-yes")
async def count_yes_rsvp():
    return await get_yes_count_service()

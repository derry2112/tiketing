from fastapi.responses import JSONResponse
from tortoise.expressions import Q

from app.model.weddingModel.rsvpModel import RSVPGuest
from app.model.weddingModel.wishesModel import Wish
from app.pydantic.wishes.rsvpPydantic import RSVPGuestCreate
from app.pydantic.wishes.wishesPydantic import WishCreate


def get_initials(name: str) -> str:
    if not name:
        return ""
    return "".join([word[0].upper() for word in name.split()])


async def create_wish_service(data: WishCreate) -> JSONResponse:
    initials = get_initials(data.nama or "")
    wish = await Wish.create(**data.dict(), initials=initials)
    return JSONResponse(
        status_code=201,
        content={
            "initials": wish.initials,
            "nama": wish.nama,
            "alamat": wish.alamat,
            "comment": wish.comment
        }
    )


async def get_all_wishes_service() -> JSONResponse:
    wishes = await Wish.all()
    return JSONResponse(
        status_code=200,
        content=[
            {
                "initials": w.initials,
                "nama": w.nama,
                "alamat": w.alamat,
                "comment": w.comment
            }
            for w in wishes
        ]
    )


async def create_rsvp_service(data: RSVPGuestCreate):
    try:
        new_rsvp = await RSVPGuest.create(**data.model_dump(exclude_unset=True))

        return JSONResponse(
            status_code=201,
            content={
                "success": True,
                "message": "RSVP created successfully",
                "data": {
                    "id": new_rsvp.id,
                    "full_name": new_rsvp.full_name,
                    "whatsapp_number": new_rsvp.whatsapp_number,
                    "address_company": new_rsvp.address_company,
                    "response": new_rsvp.response,
                },
            },
        )
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": str(e)},
        )


async def get_yes_count_service():
    try:
        count = await RSVPGuest.filter(Q(response__iexact="yes")).count()
        return JSONResponse(
            status_code=200,
            content={
                "success": True,
                "message": "Success get RSVP count with response = 'yes'",
                "count": count,
            },
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": str(e),
                "count": 0,
            },
        )

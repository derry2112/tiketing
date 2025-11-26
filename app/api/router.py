from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user

router_user_auth = APIRouter(prefix="/tickets", tags=["Auth"])


@router_user_auth.get("/get-me")
async def profile(user_info: dict = Depends(get_current_user)):
    return {"user": user_info}

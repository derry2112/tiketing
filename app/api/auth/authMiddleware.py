from clerk_backend_api.jwks_helpers.verifytoken import VerifyTokenOptions, verify_token
from fastapi import Header, HTTPException, Request
from fastapi.security.utils import get_authorization_scheme_param

from app.core.clerk import CLERK_SECRET_KEY
from app.core.config import APII, APIP, APIV
from app.core.logging import logger
from app.model.masterModel.rolesModel import User


async def get_current_user(request: Request):
    logger.info("get_current_user called")
    auth = request.headers.get("Authorization")
    scheme, token = get_authorization_scheme_param(auth)

    if scheme.lower() != "bearer" or not token:
        logger.warning("Authorization header missing or invalid")
        raise HTTPException(
            status_code=401, detail="Authorization header missing or invalid"
        )

    try:
        verify_options = VerifyTokenOptions(secret_key=CLERK_SECRET_KEY)
        verified_token = verify_token(token, verify_options)

        logger.info("Verified: OK")

        email = verified_token.get("email_addresses", [None])[0] or verified_token.get(
            "email"
        )
        logger.info(f"Verified token for email: {email}")

        if not email:
            logger.warning("Email not found in token payload")
            raise HTTPException(status_code=401, detail="Email not found in token")

        user = await User.get_or_none(email=email).prefetch_related(
            "role", "sub_role", "user_areas__area"
        )

        if not user:
            logger.warning("User with email %s not found in database", email)
            raise HTTPException(status_code=401, detail="User not registered")

        return {
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role.role_name if user.role else None,
            "sub_role": user.sub_role.sub_role_name if user.sub_role else None,
            "areas": [ua.area.area_name for ua in user.user_areas],
        }

    except Exception as e:
        logger.error("Token verification failed: %s, e")
        raise HTTPException(status_code=401, detail="Invalid or expired token") from e


async def verify_insert(x_api_key: str = Header(...)):
    if x_api_key != APII:
        raise HTTPException(status_code=403, detail="Invalid or missing API Key")


async def verify_view(x_api_key: str = Header(...)):
    if x_api_key != APIV:
        raise HTTPException(status_code=403, detail="Invalid or missing API Key")


async def verify_put(x_api_key: str = Header(...)):
    if x_api_key != APIP:
        raise HTTPException(status_code=403, detail="Invalid or missing API Key")

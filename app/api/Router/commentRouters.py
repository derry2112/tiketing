from typing import Union

from fastapi import APIRouter, Depends, Query
from fastapi.encoders import jsonable_encoder

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.commentServices import (
    create_comment_service,
    get_comments_by_ticket_service,
    like_comment_service,
    unlike_comment_service,
)
from app.core.websocket import websocket_manager
from app.pydantic.comment.commentPydantic import (
    CommentActionResponse,
    CommentCreate,
    CommentRead,
)

router_comment = APIRouter(
    prefix="/comments", tags=["Comments"], dependencies=[Depends(get_current_user)]
)

# user_info = {"email": "derry@example"}


@router_comment.post("/", response_model=CommentActionResponse)
async def create_comment(
    payload: CommentCreate,
    user_info: dict = Depends(get_current_user),
) -> CommentActionResponse:
    result = await create_comment_service(payload)

    await websocket_manager.broadcast_json(
        {
            "event": "new_comment",
            "ticket_number": payload.number_ticket,
            "user": user_info.get("email"),
            "data": jsonable_encoder(result.comment),
        }
    )

    return result


@router_comment.post("/{comment_id}/like", response_model=CommentActionResponse)
async def like_comment(comment_id: int, user_email: str) -> CommentActionResponse:
    return await like_comment_service(comment_id, user_email)


@router_comment.post("/{comment_id}/unlike", response_model=CommentActionResponse)
async def unlike_comment(comment_id: int, user_email: str) -> CommentActionResponse:
    return await unlike_comment_service(comment_id, user_email)


@router_comment.get(
    "/ticket/{number_ticket}",
    response_model=Union[list[CommentRead], CommentActionResponse],
)
async def get_comments_by_ticket(
    number_ticket: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
) -> Union[list[CommentRead], CommentActionResponse]:
    return await get_comments_by_ticket_service(number_ticket, skip, limit)

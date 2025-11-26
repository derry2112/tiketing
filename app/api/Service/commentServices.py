from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from tortoise.exceptions import IntegrityError, OperationalError

from app.api.activity.activityEntity import UserActivityLog
from app.core.logging import logger
from app.model.masterModel.rolesModel import User
from app.model.ticketsModel.ticketModel import Comment, CommentLike, Ticket
from app.pydantic.comment.commentPydantic import (
    CommentActionResponse,
    CommentCreate,
    CommentRead,
)

MAX_REPLY_DEPTH = 10


async def get_depth(comment: Comment, depth: int = 1) -> int:
    if not comment.parent:
        return depth
    parent = await comment.parent
    return await get_depth(parent, depth + 1)


async def create_comment_service(comment: CommentCreate) -> CommentActionResponse:
    parent = None
    if comment.parent_id:
        parent = await Comment.get_or_none(id=comment.parent_id)
        if not parent:
            return CommentActionResponse(
                status="failed", message="Parent comment not found"
            )

        depth = await get_depth(parent)
        if depth >= MAX_REPLY_DEPTH:
            return CommentActionResponse(
                status="failed", message=f"Max reply depth is {MAX_REPLY_DEPTH}"
            )

    user = await User.get_or_none(email=comment.email)
    if not user:
        return CommentActionResponse(status="failed", message="User not found")

    ticket = await Ticket.get_or_none(number_ticket=comment.number_ticket)
    if not ticket:
        return CommentActionResponse(status="failed", message="Ticket not found")

    new_comment = await Comment.create(
        content=comment.content,
        users=user,
        parent=parent,
        number_ticket=comment.number_ticket,
    )

    await UserActivityLog.create(
        user_email=user.email,
        action="comment",
        description=f"Commented on ticket #{comment.number_ticket}",
        comment=new_comment,
    )

    return CommentActionResponse(
        status="success",
        message="Comment created",
        comment=CommentRead(
            id=new_comment.id,
            number_ticket=new_comment.number_ticket,
            content=new_comment.content,
            email=user.email,
            parent_id=new_comment.parent_id,
            created_at=new_comment.created_at,
            like_count=0,
            liked_by=[],
            replies=[],
        ),
    )


async def like_comment_service(comment_id: int, user_email: str) -> JSONResponse:
    try:
        comment = await Comment.get_or_none(id=comment_id)
        if not comment:
            return JSONResponse(
                status_code=404,
                content=CommentActionResponse(
                    status="failed",
                    message="Comment not found",
                ).model_dump(),
            )

        user = await User.get_or_none(email=user_email)
        if not user:
            return JSONResponse(
                status_code=404,
                content=CommentActionResponse(
                    status="failed",
                    message="User not found",
                ).model_dump(),
            )

        existing_like = await CommentLike.get_or_none(
            comment_id=comment.id,
            user_email=user.email,
        )
        if existing_like:
            return JSONResponse(
                status_code=400,
                content=CommentActionResponse(
                    status="failed",
                    message="Already liked this comment",
                ).model_dump(),
            )

        await CommentLike.create(
            comment_id=comment.id,
            user_email=user.email,
        )

        await UserActivityLog.create(
            user_email=user.email,
            action="like_comment",
            description=f"Liked comment #{comment.id}",
            comment=comment,
        )

        logger.info("User %s liked comment %s", user_email, comment_id)
        return JSONResponse(
            status_code=200,
            content=CommentActionResponse(
                status="success",
                message="Comment liked",
            ).model_dump(),
        )

    except (IntegrityError, OperationalError) as e:
        logger.error("Database error liking comment: %s", str(e))
        return JSONResponse(
            status_code=500,
            content=CommentActionResponse(
                status="failed",
                message="Database error",
            ).model_dump(),
        )


async def unlike_comment_service(comment_id: int, user_email: str) -> JSONResponse:
    try:
        like = await CommentLike.get_or_none(
            comment_id=comment_id,
            user_email=user_email,
        )
        if not like:
            return JSONResponse(
                status_code=404,
                content=CommentActionResponse(
                    status="failed",
                    message="Like not found",
                ).model_dump(),
            )

        await like.delete()
        comment = await Comment.get_or_none(id=comment_id)

        await UserActivityLog.create(
            user_email=user_email,
            action="unlike_comment",
            description=f"Unliked comment #{comment_id}",
            comment=comment,
        )

        logger.info("User %s unliked comment %s", user_email, comment_id)
        return JSONResponse(
            status_code=200,
            content=CommentActionResponse(
                status="success",
                message="Comment unliked",
            ).model_dump(),
        )

    except (IntegrityError, OperationalError) as e:
        logger.error("Database error unliking comment: %s", str(e))
        return JSONResponse(
            status_code=500,
            content=CommentActionResponse(
                status="failed",
                message="Database error",
            ).model_dump(),
        )


async def get_comments_by_ticket_service(
    number_ticket: str,
    skip: int = 0,
    limit: int = 10,
) -> JSONResponse:
    try:
        logger.debug("Fetching comments for ticket: %s", number_ticket)
        comments = (
            await Comment.filter(number_ticket=number_ticket)
            .select_related("users", "parent")
            .prefetch_related("replies", "likes")
        )
        logger.debug("Total comments fetched: %d", len(comments))

        if not comments:
            logger.debug("No comments found for ticket: %s", number_ticket)
            return JSONResponse(
                status_code=404,
                content=CommentActionResponse(
                    status="failed",
                    message="No comments found for this ticket",
                ).model_dump(),
            )

        comment_children = {c.id: [] for c in comments}
        for c in comments:
            if c.parent_id:
                comment_children[c.parent_id].append(c)

        logger.debug("Built comment_children mapping for tree construction")

        def build_tree(c: Comment) -> CommentRead:
            tree = CommentRead(
                id=c.id,
                number_ticket=c.number_ticket,
                content=c.content,
                email=c.users.email,
                parent_id=c.parent_id,
                created_at=c.created_at,
                like_count=len(c.likes),
                liked_by=[like.user_email for like in c.likes],
                replies=[build_tree(r) for r in comment_children.get(c.id, [])],
            )
            logger.debug("Built CommentRead for comment ID: %d", c.id)
            return tree

        top_level = [c for c in comments if c.parent_id is None][skip : skip + limit]
        logger.debug(
            "Top-level comments to return (skip=%d, limit=%d): %d",
            skip,
            limit,
            len(top_level),
        )

        response_data = [build_tree(c).model_dump() for c in top_level]
        logger.debug(
            "Returning response with %d top-level comments", len(response_data)
        )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder(response_data),
        )

    except OperationalError as e:
        logger.error("Database error fetching comments: %s", str(e))
        return JSONResponse(
            status_code=500,
            content=CommentActionResponse(
                status="failed",
                message="Database error",
            ).model_dump(),
        )
    except Exception as e:
        logger.exception("Unexpected error fetching comments")
        return JSONResponse(
            status_code=500,
            content=CommentActionResponse(
                status="failed",
                message=str(e),
            ).model_dump(),
        )

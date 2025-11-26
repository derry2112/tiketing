from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.core.websocket import websocket_manager
from app.model.activityModel.activityModel import UserActivityLog
from app.model.masterModel.rolesModel import User

router = APIRouter()

# user_info = {"email":"derry@example"}


@router.get("/activity-logs", tags=["Activity Logs"])
async def get_user_activities(
    user_info: dict = Depends(get_current_user),
) -> List[dict]:
    email = user_info["email"]

    user = await User.get_or_none(email=email).prefetch_related("role")
    user_alias = (
        "Admin"
        if user and user.role and user.role.role_name.lower() == "admin"
        else email
    )

    logs = (
        await UserActivityLog.filter(user_email=email)
        .order_by("-created_at")
        .prefetch_related("ticket", "ticket_pic", "comment")
    )

    result: List[dict] = []
    for log in logs:
        if log.action == "create_ticket" and log.ticket:
            msg = f"{user_alias} created ticket " f"#{log.ticket.number_ticket}"
        elif log.action == "close_ticket" and log.ticket:
            msg = f"{user_alias} closed ticket " f"#{log.ticket.number_ticket}"
        elif log.action == "assign_ticket_pic" and log.ticket_pic:
            ticket_number = log.ticket_pic.ticket.number_ticket
            msg = f"{user_alias} was assigned to ticket #{ticket_number}"
        elif log.action == "comment" and log.comment:
            snippet = log.comment.content[:50]
            msg = f'{user_alias} commented: "{snippet}..."'
        elif log.action == "like_comment" and log.comment_id:
            msg = f"{user_alias} liked comment #{log.comment_id}"
        else:
            msg = log.description or f"{user_alias} did something"

        result.append(
            {
                "timestamp": log.created_at,
                "message": msg,
            }
        )

    await websocket_manager.broadcast_json(
        {
            "event": "user_activity_logs_fetched",
            "user": user_alias,
            "count": len(result),
            "timestamp": str(datetime.now()),
        }
    )

    return result

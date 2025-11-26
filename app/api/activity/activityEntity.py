from typing import Optional

from tortoise.models import Model

from app.model.activityModel.activityModel import UserActivityLog
from app.model.ticketsModel.ticketModel import Comment, Ticket, TicketPic


def is_valid_instance(obj: Optional[object], model_cls: type[Model]) -> bool:
    return obj is None or isinstance(obj, model_cls)


async def log_user_activity(
    user_email: str,
    action: str,
    description: str,
    ticket: Optional[Ticket] = None,
    ticket_pic: Optional[TicketPic] = None,
    comment: Optional[Comment] = None,
):
    if not is_valid_instance(ticket, Ticket):
        raise ValueError("Invalid ticket instance")
    if not is_valid_instance(ticket_pic, TicketPic):
        raise ValueError("Invalid ticket_pic instance")
    if not is_valid_instance(comment, Comment):
        raise ValueError("Invalid comment instance")

    log_data = {
        "user_email": user_email,
        "action": action,
        "description": description,
        "ticket": ticket,
    }

    if ticket_pic is not None:
        log_data["ticket_pic"] = ticket_pic
    if comment is not None:
        log_data["comment"] = comment

    print("[DEBUG] UserActivityLog.create payload:", log_data)

    await UserActivityLog.create(**log_data)

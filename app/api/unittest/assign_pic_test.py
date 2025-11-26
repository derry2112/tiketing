# test_assign_pics_logic.py
from datetime import datetime, timezone
from typing import List

from app.pydantic.ticket.assignPicPydantic import AssignPicRequest


# -------------------------
# Dummy classes
# -------------------------
class DummyTicket:
    def __init__(self):
        self.id = 1
        self.number_ticket = "TICKET-001"
        self.priority = None
        self.last_response = None
        self.created_at = datetime.now(timezone.utc)
        self.response_time = None
        self.last_assigned = None


class DummyUser:
    def __init__(self, email):
        self.email = email
        self.role = type("Role", (), {"role_name": "Admin"})()
        self.sub_role = type("SubRole", (), {"sub_role_name": "SubAdmin"})()


class DummyPriority:
    def __init__(self, status_name="High"):
        self.status_name = status_name


class DummyLabel:
    def __init__(self, name="Bug"):
        self.name = name


class DummyTicketPic:
    def __init__(self):
        self.updated_at = datetime.now(timezone.utc)
        self.closed_at = None


# -------------------------
# Helper function untuk test logika
# -------------------------


def assign_pics_logic(ticket, users_roles: List[AssignPicRequest]):
    """
    Fungsi logika assign PIC, murni di memory tanpa DB.
    """
    results = []
    count_ticket_pic = 0  # misal sudah ada 0 PIC

    for index, user_role in enumerate(users_roles, start=1):
        # Dummy user
        user = DummyUser(user_role.email)
        if not user:
            continue

        # Dummy priority & label
        priority = DummyPriority() if user_role.new_priority_id else None
        label = DummyLabel() if user_role.label else None
        if not priority or not label:
            continue

        # Buat ticket number
        ticket_number = f"{ticket.number_ticket}-{count_ticket_pic + index:02d}"

        # Assign first PIC ke ticket
        if index == 1:
            ticket.priority = priority
            ticket.last_assigned = datetime.now(timezone.utc)
            if not ticket.last_response and ticket.created_at:
                ticket.last_response = datetime.now(timezone.utc)
                ticket.response_time = ticket.last_response - ticket.created_at

        # Simulasi TicketPic
        ticket_pic = DummyTicketPic()

        results.append(
            {
                "email": user.email,
                "priority": priority.status_name,
                "label": label.name,
                "ticket_number": ticket_number,
                "updated_at": ticket_pic.updated_at.isoformat(),
            }
        )

    return {
        "message": "User berhasil ditugaskan",
        "number_ticket": ticket.number_ticket,
        "priority": ticket.priority.status_name if ticket.priority else None,
        "data": results,
    }


# -------------------------
# Dummy input
# -------------------------


dummy_users_roles = [
    AssignPicRequest(
        email="user1@example.com", new_priority_id=1, label=1, task_details="Task 1"
    ),
    AssignPicRequest(
        email="user2@example.com", new_priority_id=2, label=2, task_details="Task 2"
    ),
]

# -------------------------
# Tests
# -------------------------


def test_assign_pics_logic_success():
    ticket = DummyTicket()
    response = assign_pics_logic(ticket, dummy_users_roles)
    assert response["message"] == "User berhasil ditugaskan"
    assert response["number_ticket"] == "TICKET-001"
    assert len(response["data"]) == len(dummy_users_roles)
    assert response["data"][0]["priority"] == "High"
    assert response["data"][0]["label"] == "Bug"


def test_assign_pics_logic_user_missing():
    # Buat users_roles dengan data kosong
    ticket = DummyTicket()
    response = assign_pics_logic(ticket, [])
    assert response["data"] == []
    assert response["priority"] is None

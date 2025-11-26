# test_dashboard_service_logic_only.py
from collections import defaultdict
from datetime import datetime


# -------------------------
# Dummy models
# -------------------------
class DummyTicket:
    def __init__(
        self, id, email, created_at, closed_at=None, flag_del=False, status="closed"
    ):
        self.id = id
        self.email = email
        self.created_at = created_at
        self.closed_at = closed_at
        self.flag_del = flag_del
        self.ticket_status = DummyStatus(status)
        self.average_rating = None

    async def fetch_related(self, *args, **kwargs):
        return self

    async def save(self):
        return self


class DummyStatus:
    def __init__(self, kategori_name):
        self.kategori_name = kategori_name


class DummyUser:
    def __init__(self, id, email):
        self.id = id
        self.email = email


class DummyTicketPic:
    def __init__(self, id, ticket):
        self.id = id
        self.ticket = ticket


class DummyRating:
    def __init__(self, user_id, ticket_id, ticket_pic_id, rating, feedback):
        self.user_id = user_id
        self.ticket_id = ticket_id
        self.ticket_pic_id = ticket_pic_id
        self.rating = rating
        self.feedback = feedback

    async def save(self):
        return self


# -------------------------
# Logic-only functions
# -------------------------


def get_monthly_ticket_counts_sorted_logic(tickets, sort=None):
    monthly_counts = defaultdict(int)
    for ticket in tickets:
        if ticket.flag_del:
            continue
        month = ticket.created_at.strftime("%Y-%m")
        if sort and month != sort:
            continue
        monthly_counts[month] += 1
    return sorted(monthly_counts.items(), reverse=True)


def get_closed_tickets_per_month_sorted_logic(tickets, sort=None):
    monthly_counts = defaultdict(int)
    for ticket in tickets:
        if ticket.flag_del or not ticket.closed_at:
            continue
        month = ticket.closed_at.strftime("%Y-%m")
        if sort and month != sort:
            continue
        monthly_counts[month] += 1
    return sorted(monthly_counts.items(), reverse=True)


def get_top_ticket_creators_per_month_logic(tickets, limit=5, search=None, sort=None):
    count_by_month = defaultdict(lambda: defaultdict(int))
    for ticket in tickets:
        if ticket.flag_del:
            continue
        email = ticket.email
        month = ticket.created_at.strftime("%Y-%m")
        if search and search.lower() not in email.lower():
            continue
        if sort and month != sort:
            continue
        count_by_month[month][email] += 1
    result = {}
    for month, user_counts in sorted(count_by_month.items(), reverse=True):
        sorted_users = sorted(user_counts.items(), key=lambda x: x[1], reverse=True)[
            :limit
        ]
        result[month] = sorted_users
    return result


def create_ticket_rating_logic(user, ticket, rating_data, existing_rating=None):
    if not user:
        return "User not found"
    if not ticket:
        return "Ticket not found"
    if ticket.ticket_status.kategori_name.lower() != "closed":
        return "Ticket not closed yet"

    if existing_rating:
        existing_rating.rating = rating_data["rating"]
        existing_rating.feedback = rating_data["feedback"]
        message = "Rating updated successfully."
        rating_obj = existing_rating
    else:
        rating_obj = DummyRating(
            user_id=user.id,
            ticket_id=ticket.id,
            ticket_pic_id=rating_data.get("ticket_pic_id"),
            rating=rating_data["rating"],
            feedback=rating_data["feedback"],
        )
        message = "Rating submitted successfully."

    ticket.average_rating = rating_obj.rating
    return message


# -------------------------
# Tests
# -------------------------


def test_monthly_ticket_counts_sorted():
    t1 = DummyTicket(1, "a@mail.com", datetime(2023, 1, 10))
    t2 = DummyTicket(2, "b@mail.com", datetime(2023, 1, 20))
    t3 = DummyTicket(3, "c@mail.com", datetime(2023, 2, 5))
    result = get_monthly_ticket_counts_sorted_logic([t1, t2, t3])
    assert result[0][0] in ["2023-02", "2023-01"]
    assert sum(c for _, c in result) == 3


def test_closed_tickets_per_month_sorted():
    t1 = DummyTicket(
        1, "a@mail.com", datetime(2023, 1, 1), closed_at=datetime(2023, 1, 15)
    )
    t2 = DummyTicket(
        2, "b@mail.com", datetime(2023, 2, 1), closed_at=datetime(2023, 2, 20)
    )
    t3 = DummyTicket(3, "c@mail.com", datetime(2023, 3, 1))  # not closed
    result = get_closed_tickets_per_month_sorted_logic([t1, t2, t3])
    assert ("2023-03", 1) not in result
    assert sum(c for _, c in result) == 2


def test_top_ticket_creators_per_month():
    t1 = DummyTicket(1, "a@mail.com", datetime(2023, 1, 1))
    t2 = DummyTicket(2, "a@mail.com", datetime(2023, 1, 2))
    t3 = DummyTicket(3, "b@mail.com", datetime(2023, 1, 3))
    t4 = DummyTicket(4, "c@mail.com", datetime(2023, 2, 1))
    result = get_top_ticket_creators_per_month_logic([t1, t2, t3, t4], limit=2)
    assert "2023-01" in result
    assert result["2023-01"][0][0] == "a@mail.com"
    assert result["2023-01"][0][1] == 2


def test_create_ticket_rating_logic_success_and_update():
    user = DummyUser(1, "u@mail.com")
    ticket = DummyTicket(
        1, "u@mail.com", datetime(2023, 1, 1), closed_at=datetime(2023, 1, 5)
    )
    rating_data = {"rating": 4, "feedback": "Good", "ticket_id": 1}
    message = create_ticket_rating_logic(user, ticket, rating_data)
    assert message == "Rating submitted successfully."
    assert ticket.average_rating == 4

    # update
    existing = DummyRating(1, 1, None, 3, "Old")
    rating_data2 = {"rating": 5, "feedback": "Excellent", "ticket_id": 1}
    message2 = create_ticket_rating_logic(
        user, ticket, rating_data2, existing_rating=existing
    )
    assert message2 == "Rating updated successfully."
    assert existing.rating == 5
    assert ticket.average_rating == 5


def test_create_ticket_rating_logic_failures():
    # no user
    ticket = DummyTicket(
        1, "u@mail.com", datetime(2023, 1, 1), closed_at=datetime(2023, 1, 5)
    )
    msg = create_ticket_rating_logic(None, ticket, {"rating": 3, "feedback": "ok"})
    assert msg == "User not found"

    # no ticket
    user = DummyUser(1, "u@mail.com")
    msg = create_ticket_rating_logic(user, None, {"rating": 3, "feedback": "ok"})
    assert msg == "Ticket not found"

    # not closed ticket
    t2 = DummyTicket(
        2, "u@mail.com", datetime(2023, 1, 1), closed_at=None, status="open"
    )
    msg = create_ticket_rating_logic(user, t2, {"rating": 2, "feedback": "bad"})
    assert msg == "Ticket not closed yet"

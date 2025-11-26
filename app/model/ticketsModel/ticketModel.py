from tortoise import fields
from tortoise.models import Model


class Label(Model):
    id = fields.IntField(pk=True)
    name = fields.CharField(max_length=255, unique=True)
    created_at = fields.DatetimeField(auto_now_add=True, use_tz=True)
    updated_at = fields.DatetimeField(auto_now=True, use_tz=True)
    deleted_at = fields.DatetimeField(null=True, use_tz=True)
    modified_by = fields.CharField(max_length=100, null=True)

    class Meta:
        table = "labels"


class Ticket(Model):
    id = fields.IntField(pk=True)
    title = fields.CharField(max_length=255)
    number_ticket = fields.CharField(max_length=255, unique=True)
    email = fields.CharField(max_length=255)
    email_pelapor = fields.CharField(max_length=255, null=True)
    contact_number = fields.CharField(max_length=15)
    name = fields.CharField(max_length=255)
    description = fields.TextField()
    location = fields.CharField(max_length=255)
    last_response = fields.DatetimeField(null=True)
    last_assigned = fields.DatetimeField(null=True)
    ticket_status = fields.ForeignKeyField(
        "models.KategoriTiket", related_name="tickets", null=True
    )
    priority = fields.ForeignKeyField(
        "models.PriorityStatus", related_name="tickets", null=True
    )
    item_info = fields.ForeignKeyField("models.Item", related_name="tickets", null=True)
    flag_del = fields.BooleanField(default=False)
    created_at = fields.DatetimeField(auto_now_add=True, tz=True)
    updated_at = fields.DatetimeField(auto_now=True, tz=True)
    deleted_at = fields.DatetimeField(null=True)
    closed_at = fields.DatetimeField(null=True)
    response_time = fields.CharField(max_length=10, null=True)
    average_rating = fields.FloatField(null=True)
    hold_start = fields.DatetimeField(null=True)
    hold_end = fields.DatetimeField(null=True)
    hold_response = fields.CharField(max_length=8, null=True)
    hold_reason = fields.TextField()

    tickets_pic = fields.ReverseRelation["TicketPic"]
    attachments = fields.ReverseRelation["TicketAttachment"]

    class Meta:
        table = "tickets"


class TicketPic(Model):
    id = fields.IntField(pk=True)
    ticket = fields.ForeignKeyField(
        "models.Ticket", related_name="ticket_pics", on_delete=fields.CASCADE
    )
    user = fields.ForeignKeyField(
        "models.User", related_name="ticket_pics", on_delete=fields.CASCADE
    )
    role = fields.CharField(max_length=50, null=True)
    task_details = fields.TextField(null=True)
    ticket_number = fields.CharField(max_length=50, unique=True)
    is_closed = fields.BooleanField(default=False)
    updated_at = fields.DatetimeField(auto_now=True)
    closed_at = fields.DatetimeField(null=True, use_tz=True)
    priority_id = fields.IntField(null=True)
    assign = fields.IntField(null=True)
    response_time = fields.CharField(max_length=10, null=True)
    hold_start = fields.DatetimeField(null=True, use_tz=True)
    hold_end = fields.DatetimeField(null=True, use_tz=True)
    hold_response = fields.CharField(max_length=8, null=True)
    hold_reason = fields.TextField(null=True)
    last_response = fields.DatetimeField(null=True)
    last_assigned = fields.DatetimeField(null=True)

    ticket_labels: fields.ReverseRelation["TicketLabel"]

    class Meta:
        table = "tickets_pic"


class TicketRating(Model):
    id = fields.IntField(pk=True)
    ticket = fields.ForeignKeyField(
        "models.Ticket", related_name="ratings", null=True, on_delete=fields.CASCADE
    )
    ticket_pic = fields.ForeignKeyField(
        "models.TicketPic", related_name="ratings", null=True, on_delete=fields.CASCADE
    )
    user = fields.ForeignKeyField(
        "models.User", related_name="ticket_ratings", on_delete=fields.CASCADE
    )
    rating = fields.IntField()
    feedback = fields.TextField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "ticket_ratings"


class TicketLabel(Model):
    id = fields.IntField(pk=True)
    ticket_pic = fields.ForeignKeyField(
        "models.TicketPic", related_name="ticket_labels", on_delete=fields.CASCADE
    )
    label = fields.ForeignKeyField(
        "models.Label", related_name="ticket_labels", on_delete=fields.CASCADE
    )
    updated_at = fields.DatetimeField(auto_now=True, use_tz=True)
    deleted_at = fields.DatetimeField(null=True, use_tz=True)
    modified_by = fields.CharField(max_length=100, null=True)

    class Meta:
        table = "ticket_labels"
        unique_together = ("ticket_pic", "label")


class Comment(Model):
    id = fields.IntField(pk=True)
    number_ticket = fields.CharField(max_length=255, null=True)
    content = fields.TextField()
    users = fields.ForeignKeyField("models.User", related_name="comments")
    parent = fields.ForeignKeyField("models.Comment", related_name="replies", null=True)
    created_at = fields.DatetimeField(auto_now_add=True)


class CommentLike(Model):
    id = fields.IntField(pk=True)
    comment = fields.ForeignKeyField("models.Comment", related_name="likes")
    user_email = fields.CharField(max_length=255)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "commentlike"


class Chat(Model):
    id = fields.IntField(pk=True)
    sender = fields.ForeignKeyField("models.User", related_name="sent_messages")
    receiver = fields.ForeignKeyField("models.User", related_name="received_messages")
    message = fields.TextField()
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "chats"
        indexes = (("sender", "receiver", "created_at"),)


class TicketAttachment(Model):
    id = fields.IntField(pk=True)
    ticket = fields.ForeignKeyField(
        "models.Ticket", related_name="attachments", on_delete=fields.CASCADE
    )
    file_url = fields.CharField(max_length=500)

    class Meta:
        table = "ticket_attachments"

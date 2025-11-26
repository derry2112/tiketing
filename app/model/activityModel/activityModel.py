from tortoise import fields
from tortoise.models import Model


class UserActivityLog(Model):
    id = fields.IntField(pk=True)
    user_email = fields.CharField(max_length=255)
    action = fields.CharField(max_length=100)
    description = fields.TextField()
    ticket = fields.ForeignKeyField(
        "models.Ticket", related_name="activity_logs", null=True
    )
    ticket_pic = fields.ForeignKeyField(
        "models.TicketPic", related_name="activity_logs", null=True
    )
    comment = fields.ForeignKeyField(
        "models.Comment", related_name="activity_logs", null=True
    )
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "user_activity_logs"

from tortoise import fields
from tortoise.models import Model


class PriorityStatus(Model):
    id = fields.IntField(pk=True)
    status_name = fields.CharField(max_length=50)
    created_at = fields.DatetimeField(auto_now_add=True, use_tz=True)
    updated_at = fields.DatetimeField(auto_now=True, use_tz=True)
    deleted_at = fields.DatetimeField(null=True, use_tz=True)
    modified_by = fields.CharField(max_length=100, null=True)

    class Meta:
        table = "priority_status"

from tortoise import fields
from tortoise.models import Model


class ItemInfo(Model):
    id = fields.IntField(pk=True)
    item_name = fields.CharField(max_length=50)

    class Meta:
        table = "item_info"

from tortoise import fields
from tortoise.models import Model


class Wish(Model):
    id = fields.IntField(pk=True)
    initials = fields.CharField(max_length=10, null=True)
    nama = fields.CharField(max_length=100)
    alamat = fields.CharField(max_length=150, null=True)
    comment = fields.TextField()

    class Meta:
        table = "wishes"

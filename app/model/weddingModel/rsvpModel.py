from tortoise import fields
from tortoise.models import Model


class RSVPGuest(Model):
    id = fields.IntField(pk=True)
    full_name = fields.CharField(max_length=100)
    whatsapp_number = fields.CharField(max_length=20)
    address_company = fields.CharField(max_length=150, null=True)
    response = fields.CharField(max_length=10)

    class Meta:
        table = "rsvp_guest"

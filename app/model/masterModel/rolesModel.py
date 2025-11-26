from tortoise import fields
from tortoise.models import Model


class Role(Model):
    id = fields.IntField(pk=True)
    role_name = fields.CharField(max_length=50)

    class Meta:
        table = "main_roles"


class RolePermission(Model):
    id = fields.IntField(pk=True)
    role = fields.ForeignKeyField(
        "models.Role", related_name="role_permissions", on_delete=fields.CASCADE
    )
    permission_name = fields.CharField(max_length=50)
    allowed = fields.BooleanField(default=False)

    class Meta:
        table = "role_permissions"
        unique_together = ("role", "permission_name")


class UserPermission(Model):
    id = fields.IntField(pk=True)
    user = fields.ForeignKeyField(
        "models.User", related_name="user_permissions", on_delete=fields.CASCADE
    )
    permission_name = fields.CharField(max_length=50)
    allowed = fields.BooleanField(null=True)

    class Meta:
        table = "user_permissions"
        unique_together = ("user", "permission_name")


class Wilayah(Model):
    id = fields.IntField(pk=True)
    wilayah = fields.CharField(max_length=50)
    kd_wilayah = fields.CharField(max_length=10, unique=True)
    areas: fields.ReverseRelation["Area"]
    created_at = fields.DatetimeField(auto_now=True, use_tz=True)
    updated_at = fields.DatetimeField(auto_now=True, use_tz=True)
    deleted_at = fields.DatetimeField(null=True, use_tz=True)
    modified_by = fields.CharField(max_length=100, null=True)

    class Meta:
        table = "wilayah"


class Area(Model):
    id = fields.IntField(pk=True)
    area_name = fields.CharField(max_length=255, unique=True)
    kd_wilayah = fields.ForeignKeyField(
        "models.Wilayah",
        related_name="areas",
        source_field="kd_wilayah",
        on_delete=fields.CASCADE,
    )
    kd_areas = fields.CharField(max_length=20, null=True)
    created_at = fields.DatetimeField(auto_now=True, use_tz=True)
    updated_at = fields.DatetimeField(auto_now=True, use_tz=True)
    deleted_at = fields.DatetimeField(null=True, use_tz=True)
    modified_by = fields.CharField(max_length=100, null=True)
    area_users: fields.ReverseRelation["UserArea"]

    class Meta:
        table = "areas"


class UserArea(Model):
    id = fields.IntField(pk=True)
    user = fields.ForeignKeyField(
        "models.User", related_name="user_areas", on_delete=fields.CASCADE
    )
    area = fields.ForeignKeyField(
        "models.Area", related_name="area_users", on_delete=fields.CASCADE
    )

    class Meta:
        table = "user_areas"
        unique_together = ("user", "area")


class User(Model):
    id = fields.IntField(pk=True)
    email = fields.CharField(max_length=255, unique=True)
    name = fields.CharField(max_length=255, null=True)
    role = fields.ForeignKeyField(
        "models.Role", related_name="users", null=True, on_delete=fields.SET_NULL
    )
    sub_role = fields.ForeignKeyField(
        "models.SubRole", related_name="users", null=True, on_delete=fields.SET_NULL
    )
    user_areas: fields.ReverseRelation["UserArea"]
    created_at = fields.DatetimeField(auto_now_add=True, use_tz=True)
    updated_at = fields.DatetimeField(auto_now=True, use_tz=True)
    deleted_at = fields.DatetimeField(null=True, use_tz=True)
    modified_by = fields.CharField(max_length=100, null=True)

    class Meta:
        table = "users"


class SubRole(Model):
    id = fields.IntField(pk=True)
    role = fields.ForeignKeyField("models.Role", related_name="sub_roles")
    sub_role_name = fields.CharField(max_length=255)

    class Meta:
        table = "sub_roles"

from tortoise import fields
from tortoise.models import Model


class Lembur(Model):
    id = fields.IntField(pk=True)
    penerima = fields.CharField(max_length=100)
    perihal = fields.TextField()
    tim_penanggung = fields.TextField()
    penanggung_jawab = fields.CharField(max_length=100)
    tembusan = fields.TextField(null=True)
    pekerjaan = fields.TextField()
    waktu_mulai = fields.DateField()
    waktu_selesai = fields.DateField()
    jam_mulai = fields.TimeField(default="00:00")
    jam_selesai = fields.TimeField(default="00:00")
    tim_it = fields.TextField()
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    qr_url = fields.TextField(null=True)
    number_tiket = fields.CharField(max_length=50, null=True)
    area = fields.CharField(max_length=100, null=True)
    file_name = fields.CharField(max_length=255, null=True)

    class Meta:
        table = "lembur"


class Satuan(Model):
    id = fields.IntField(pk=True)
    nama = fields.CharField(max_length=100)
    deleted_at = fields.DatetimeField(null=True, use_tz=True)
    modified_by = fields.CharField(max_length=100, null=True)
    created_at = fields.DatetimeField(auto_now_add=True, use_tz=True)
    updated_at = fields.DatetimeField(auto_now=True, use_tz=True)

    class Meta:
        table = "satuan"


class Item(Model):
    id = fields.IntField(pk=True)
    nama = fields.CharField(max_length=255, null=False)
    qty = fields.IntField(default=0)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    is_deleted = fields.BooleanField(default=False)
    deleted_at = fields.DatetimeField(null=True)
    modified_by = fields.CharField(max_length=100, null=True)

    # deleted_by = fields.IntField(null=True)

    class Meta:
        table = "item"


class SuratJalan(Model):
    id = fields.IntField(pk=True)
    pengirim = fields.CharField(max_length=100)
    nama_barang = fields.CharField(max_length=255)
    quantity = fields.IntField()
    unit = fields.CharField(max_length=20)
    keterangan = fields.TextField(null=True)
    item = fields.ForeignKeyField(
        "models.Item", related_name="surat_jalan", on_delete=fields.CASCADE
    )
    uploader = fields.ForeignKeyField(
        "models.User",
        related_name="surat_jalan_uploads",
        null=True,
        on_delete=fields.SET_NULL,
    )
    file_url = fields.CharField(max_length=255, null=True)
    nomor = fields.CharField(max_length=20, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    qr_url = fields.TextField(null=True)
    number_tiket = fields.CharField(max_length=50, null=True)
    file_name = fields.CharField(max_length=255, null=True)

    class Meta:
        table = "suratjalan"


class Memo(Model):
    id = fields.IntField(pk=True)
    penerima = fields.CharField(max_length=100)
    penggantian = fields.CharField(max_length=100)
    lokasi = fields.CharField(max_length=100)
    pengirim = fields.CharField(max_length=100)
    barang_baru = fields.CharField(max_length=100, null=True)
    kode_gp = fields.CharField(max_length=50)
    nama_barang = fields.CharField(max_length=100)
    barcod = fields.CharField(max_length=100)
    kondisi = fields.TextField(null=True)
    uploader = fields.ForeignKeyField(
        "models.User",
        related_name="uploaded_memos",
        null=True,
        on_delete=fields.SET_NULL,
    )
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    qr_url = fields.TextField(null=True)
    satuan = fields.CharField(max_length=100)
    number_tiket = fields.CharField(max_length=500, null=True)
    file_name = fields.CharField(max_length=255, null=True)

    class Meta:
        table = "memo"


class PreOrder(Model):
    id = fields.IntField(pk=True)
    penerima = fields.CharField(max_length=255)
    jenis = fields.CharField(max_length=100)
    alamat = fields.TextField()
    nama = fields.CharField(max_length=255, null=True)
    jumlah = fields.IntField(null=True)
    keterangan = fields.TextField(null=True)
    harga = fields.DecimalField(max_digits=12, decimal_places=2, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    number_tiket = fields.CharField(max_length=50, null=True)
    file_name = fields.CharField(max_length=255, null=True)

    class Meta:
        table = "preorders"


class MasterGP(Model):
    id = fields.IntField(pk=True)
    item_class_code = fields.CharField(max_length=100, null=True)
    item_number = fields.CharField(max_length=100, null=True)
    item_description = fields.TextField(null=True)
    purchasing_uom = fields.CharField(max_length=50, null=True)
    jenis = fields.CharField(max_length=100, null=True)
    number_tiket = fields.CharField(max_length=50, null=True)
    created_at = fields.DatetimeField(auto_now_add=True, use_tz=True)
    updated_at = fields.DatetimeField(auto_now=True, use_tz=True)
    deleted_at = fields.DatetimeField(null=True, use_tz=True)
    modified_by = fields.CharField(max_length=100, null=True)

    class Meta:
        table = "master_gp"

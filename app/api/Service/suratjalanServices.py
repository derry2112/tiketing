import hashlib
import uuid
from datetime import datetime, timedelta
from io import BytesIO
from typing import List

import qrcode
from botocore.exceptions import ClientError
from fastapi.responses import JSONResponse, StreamingResponse
from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError
from tortoise.expressions import Q
from tortoise.transactions import in_transaction

from app.core.config import BASE_URL_FILE, QR_BASE_FOLDER, S3_BUCKET_NAME, s3_client
from app.core.logging import logger
from app.model.masterItem.itemModels import Item, SuratJalan
from app.model.masterModel.rolesModel import User
from app.pydantic.suratjalan.suratjalanPydantic import (
    BaseResponse,
    SuratJalanCreate,
    SuratJalanOut,
    SuratJalanResponse,
)
from app.utils.itemFileValidate import upload_file_to_s3


def generate_md5_base(nomor: str, surat_jalan_id: int) -> str:
    raw = f"{nomor}_{surat_jalan_id}".encode("utf-8")
    return hashlib.md5(raw, usedforsecurity=False).hexdigest()


async def generate_nomor_surat_jalan():
    today = datetime.utcnow().date()
    start = datetime.combine(today, datetime.min.time())
    end = start + timedelta(days=1)

    count_today = await SuratJalan.filter(
        created_at__gte=start, created_at__lt=end
    ).count()
    nomor = f"{today.strftime('%Y/%m/%d')}-{str(count_today + 1).zfill(3)}"
    return nomor


async def create_multiple_surat_jalan(
    items: List[SuratJalanCreate], user_info: dict
) -> BaseResponse:
    async with in_transaction() as transaction:
        try:
            logger.info("Starting to create multiple Surat Jalan...")

            email = user_info.get("email")
            if not email:
                return BaseResponse(status="failed", message="Invalid user info")

            user_obj = await User.get_or_none(email=email)
            if not user_obj:
                return BaseResponse(status="failed", message="User not found")

            surat_jalan_list: List[SuratJalanOut] = []

            for idx, item_data in enumerate(items, start=1):
                nomor = await generate_nomor_surat_jalan()

                if not await Item.exists(id=item_data.item_id):
                    return BaseResponse(
                        status="failed",
                        message=f"Item with id {item_data.item_id} not found",
                    )

                surat_jalan = await SuratJalan.create(
                    number_tiket=item_data.number_tiket,
                    pengirim=item_data.pengirim,
                    nama_barang=item_data.nama_barang,
                    quantity=item_data.quantity,
                    unit=item_data.unit,
                    keterangan=item_data.keterangan or "",
                    item_id=item_data.item_id,
                    uploader_id=user_obj.id,
                    nomor=nomor,
                    file_name=item_data.file_name,
                    # file_name=f"{item_data.number_tiket}_"
                    # f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                    qr_url="",
                )

                qr_url_target = f"{BASE_URL_FILE}suratjalan/{surat_jalan.id}"
                qr = qrcode.QRCode(box_size=10, border=4)
                qr.add_data(qr_url_target)
                qr.make(fit=True)
                img = qr.make_image()
                buffer = BytesIO()
                img.save(buffer, format="PNG")

                if buffer.getbuffer().nbytes == 0:
                    return BaseResponse(
                        status="failed", message="QR code generation failed"
                    )

                md5_base = generate_md5_base(nomor, surat_jalan.id)
                unique_suffix = (
                    f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_"
                    f"{uuid.uuid4().hex[:6]}"
                )

                s3_key = f"{QR_BASE_FOLDER}surat_qr/{md5_base}_{unique_suffix}.png"
                buffer.seek(0)
                qr_url = upload_file_to_s3(buffer, S3_BUCKET_NAME, s3_key)
                qr_filename = qr_url.split("/")[-1]

                if not qr_url:
                    raise RuntimeError("QR upload failed")

                surat_jalan.qr_url = qr_filename
                await surat_jalan.save()

                surat_jalan_list.append(
                    SuratJalanOut(
                        id=surat_jalan.id,
                        number_tiket=surat_jalan.number_tiket,
                        pengirim=surat_jalan.pengirim,
                        nama_barang=surat_jalan.nama_barang,
                        quantity=surat_jalan.quantity,
                        unit=surat_jalan.unit,
                        keterangan=surat_jalan.keterangan,
                        item_id=surat_jalan.item_id,
                        uploader_id=surat_jalan.uploader_id,
                        nomor=surat_jalan.nomor,
                        qr_url=surat_jalan.qr_url,
                        file_name=surat_jalan.file_name,
                        created_at=surat_jalan.created_at,
                        updated_at=surat_jalan.updated_at,
                    )
                )

            logger.info("All Surat Jalan entries created successfully.")
            return BaseResponse(
                status="success",
                message="Multiple Surat Jalan successfully created",
                data=surat_jalan_list,
            )

        except (IntegrityError, OperationalError) as e:
            logger.error("Database error during Surat Jalan creation: %s", str(e))
            await transaction.rollback()
            return BaseResponse(status="failed", message="Database error")

        except Exception as e:
            logger.exception("Unexpected error during Surat Jalan creation")
            await transaction.rollback()
            return BaseResponse(status="failed", message=str(e))


async def get_qr_file_service(file_name: str):
    s3_key = f"{QR_BASE_FOLDER}surat_qr/{file_name}"

    try:
        s3_object = s3_client.get_object(Bucket=S3_BUCKET_NAME, Key=s3_key)
        file_stream = s3_object["Body"]

        logger.info("QR file %s fetched successfully", file_name)

        return StreamingResponse(
            file_stream,
            media_type="image/png",
            headers={"Content-Disposition": f"inline; filename={file_name}"},
        )

    except ClientError as e:
        logger.error("QR file %s not found in S3: %s", file_name, str(e))

        surat_jalan = await SuratJalan.get_or_none(qr_url=file_name)
        if surat_jalan:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "failed",
                    "message": "File not found in S3 but record exists in DB",
                    "surat_jalan_id": surat_jalan.id,
                },
            )

        return JSONResponse(
            status_code=404,
            content={
                "status": "failed",
                "message": "File not found",
                "file_name": file_name,
            },
        )

    except Exception:
        logger.exception("Unexpected error fetching QR file: %s", file_name)
        return JSONResponse(
            status_code=500,
            content={
                "status": "failed",
                "message": "Internal server error",
                "file_name": file_name,
            },
        )


async def get_all_surat_jalan_service(data: SuratJalanResponse) -> BaseResponse:
    try:
        sort_order = "-" if data.sort_by.startswith("-") else ""
        sort_field = data.sort_by.lstrip("-")

        query = SuratJalan.all()
        if data.search:
            query = query.filter(
                Q(nama_barang__icontains=data.search) | Q(nomor__icontains=data.search)
            )

        surat_jalan_list = (
            await query.order_by(f"{sort_order}{sort_field}")
            .offset(data.skip)
            .limit(data.limit)
            .all()
        )
        await query.count()

        result = [SuratJalanOut.model_validate(sj) for sj in surat_jalan_list]

        return BaseResponse(
            status="success", message="Data surat jalan berhasil diambil", data=result
        )

    except (IntegrityError, OperationalError) as e:
        logger.error("Database error fetching Surat Jalan: %s", str(e))
        return BaseResponse(status="failed", message="Database error")
    except Exception as e:
        logger.exception("Unexpected error fetching Surat Jalan")
        return BaseResponse(status="failed", message=str(e))


async def get_surat_jalan_by_id_service(surat_jalan_id: int) -> BaseResponse:
    try:
        surat_jalan = await SuratJalan.get(id=surat_jalan_id)
        return BaseResponse(
            status="success",
            message="Surat Jalan retrieved successfully",
            data=[SuratJalanOut.model_validate(surat_jalan)],
        )
    except DoesNotExist:
        logger.warning("Surat Jalan %s not found", surat_jalan_id)
        return BaseResponse(status="failed", message="Surat Jalan not found")
    except (IntegrityError, OperationalError) as e:
        logger.error(
            "Database error fetching Surat Jalan %s: %s", surat_jalan_id, str(e)
        )
        return BaseResponse(status="failed", message="Database error")
    except Exception as e:
        logger.exception("Unexpected error fetching Surat Jalan %s", surat_jalan_id)
        return BaseResponse(status="failed", message=str(e))

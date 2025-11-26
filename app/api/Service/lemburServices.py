import hashlib
import uuid
from datetime import datetime

# Define the timezone
from io import BytesIO
from typing import List
from zoneinfo import ZoneInfo

import qrcode
from botocore.exceptions import ClientError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, StreamingResponse
from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError
from tortoise.expressions import Q
from tortoise.transactions import in_transaction

from app.core.config import BASE_URL_FILE, QR_BASE_FOLDER, S3_BUCKET_NAME, s3_client
from app.core.logging import logger
from app.model.masterItem.itemModels import Lembur
from app.pydantic.lembur.lemburPydantic import (
    LemburCreate,
    LemburDetailResponse,
    LemburOut,
    LemburResponse,
    PaginatedLemburResponse,
)
from app.utils.itemFileValidate import upload_file_to_s3

jakarta_tz = ZoneInfo("Asia/Jakarta")


def generate_md5_base(number_tiket: str, lembur_id: int) -> str:
    raw = f"{number_tiket}_{lembur_id}".encode("utf-8")
    return hashlib.md5(raw, usedforsecurity=False).hexdigest()


async def generate_nomor_lembur():
    today = datetime.utcnow().date()
    start = datetime.combine(today, datetime.min.time())

    count_today = await Lembur.filter(created_at__gte=start).count()
    nomor = f"{today.strftime('%Y/%m/%d')}-{str(count_today + 1).zfill(3)}"
    return nomor


async def create_multiple_lembur_service(items: List[LemburCreate]):
    success_count = 0
    failed_items = []

    async with in_transaction() as transaction:
        try:
            logger.info("Starting creation of %d Lembur entries", len(items))

            for idx, item in enumerate(items, start=1):

                try:
                    created_at = datetime.now(jakarta_tz)
                    updated_at = datetime.now(jakarta_tz)

                    waktu_mulai = item.waktu_mulai
                    waktu_selesai = item.waktu_selesai
                    jam_mulai = item.jam_mulai
                    jam_selesai = item.jam_selesai

                    if waktu_selesai < waktu_mulai:
                        raise ValueError(
                            "End time must be greater than start time or"
                            "same with start time"
                        )

                    lembur = await Lembur.create(
                        penerima=item.penerima,
                        perihal=item.perihal,
                        tim_penanggung=item.tim_penanggung,
                        penanggung_jawab=item.penanggung_jawab,
                        tembusan=item.tembusan,
                        pekerjaan=item.pekerjaan,
                        waktu_mulai=waktu_mulai,
                        jam_mulai=jam_mulai,
                        waktu_selesai=waktu_selesai,
                        jam_selesai=jam_selesai,
                        area=item.area,
                        tim_it=item.tim_it,
                        qr_url="",
                        created_at=created_at,
                        updated_at=updated_at,
                        number_tiket=item.number_tiket,
                        file_name=item.file_name,
                        # file_name=f"{item.number_tiket}_"
                        # f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                    )

                    qr_url_target = f"{BASE_URL_FILE}lembur/{lembur.id}"
                    qr = qrcode.QRCode(box_size=10, border=4)
                    qr.add_data(qr_url_target)
                    qr.make(fit=True)
                    img = qr.make_image()
                    buffer = BytesIO()
                    img.save(buffer, format="PNG")

                    if buffer.getbuffer().nbytes == 0:
                        raise RuntimeError("QR code generation failed")

                    md5_base = generate_md5_base(item.number_tiket, lembur.id)
                    unique_suffix = (
                        f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_"
                        f"{uuid.uuid4().hex[:6]}"
                    )
                    s3_key = f"{QR_BASE_FOLDER}lembur_qr/{md5_base}_{unique_suffix}.png"
                    buffer.seek(0)
                    qr_url = upload_file_to_s3(buffer, S3_BUCKET_NAME, s3_key)
                    qr_filename = lembur.qr_url = qr_url.split("/")[-1]

                    if not qr_url:
                        raise RuntimeError("QR upload failed")

                    lembur.qr_url = qr_filename
                    await lembur.save()

                    success_count += 1
                    logger.info(
                        "[%d/%d] Lembur for '%s' created successfully",
                        idx,
                        len(items),
                        item.penerima,
                    )

                except Exception as e:
                    failed_items.append(
                        {
                            "index": idx,
                            "penerima": item.penerima,
                            "error": str(e),
                        }
                    )

            result = {
                "message": "Lembur creation process completed",
                "success": success_count,
                "failed": len(failed_items),
                "failed_items": failed_items,
            }

            return JSONResponse(status_code=200, content=jsonable_encoder(result))

        except (IntegrityError, OperationalError) as db_err:
            await transaction.rollback()
            result = {
                "message": "Database error",
                "success": 0,
                "failed_items": [str(db_err)],
            }
            return JSONResponse(status_code=500, content=jsonable_encoder(result))

        except Exception as e:
            await transaction.rollback()
            result = {
                "message": str(e),
                "success": 0,
                "failed_items": [],
            }
            return JSONResponse(status_code=500, content=jsonable_encoder(result))


async def get_qr_file_service(file_name: str):
    s3_key = f"{QR_BASE_FOLDER}lembur_qr/{file_name}"
    lembur = await Lembur.get_or_none(qr_url=file_name)
    if not lembur:
        return JSONResponse(
            status_code=404,
            content={"status": "failed", "message": "Lembur not found"},
        )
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

        memo = await Lembur.get_or_none(qr_url=file_name)
        if memo:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "failed",
                    "message": "File not found in S3 but record exists in DB",
                    "memo_id": memo.id,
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


async def get_lembur_by_id_service(lembur_id: int) -> LemburDetailResponse:
    try:
        lembur = await Lembur.get(id=lembur_id)
        return LemburDetailResponse(
            message="Successfully retrieved Lembur",
            data=LemburOut.from_orm(lembur),
        )
    except DoesNotExist:
        logger.warning("Lembur ID %s not found", lembur_id)
        return LemburDetailResponse(message="Lembur not found", data=None)
    except (IntegrityError, OperationalError) as db_err:
        logger.error("Database error fetching Lembur %s: %s", lembur_id, db_err)
        return LemburDetailResponse(message="Database error", data=None)
    except Exception as e:
        logger.exception("Unexpected error fetching Lembur %s", lembur_id)
        return LemburDetailResponse(message=str(e), data=None)


async def get_all_lembur_service(data: LemburResponse) -> PaginatedLemburResponse:
    try:
        allowed_sort_fields = {
            "created_at",
            "updated_at",
            "penerima",
            "hari",
            "penanggung_jawab",
            "pekerjaan",
        }
        sort_by = data.sort_by if data.sort_by in allowed_sort_fields else "created_at"
        order_prefix = "-" if data.order == "desc" else ""
        sort_expr = f"{order_prefix}{sort_by}"

        query = Lembur.all()
        if data.search:
            query = query.filter(
                Q(penerima__icontains=data.search)
                | Q(penanggung_jawab__icontains=data.search)
                | Q(pekerjaan__icontains=data.search)
            )

        total = await query.count()
        lembur_data = (
            await query.order_by(sort_expr).offset(data.skip).limit(data.limit)
        )
        items = [LemburOut.from_orm(u) for u in lembur_data]

        return PaginatedLemburResponse(
            total=total,
            skip=data.skip,
            limit=data.limit,
            data=items,
            message=(
                "Successfully retrieved Lembur data"
                if items
                else "No Lembur data found"
            ),
        )

    except (IntegrityError, OperationalError) as db_err:
        logger.error("Database error fetching Lembur list: %s", db_err)
        return PaginatedLemburResponse(
            total=0, skip=data.skip, limit=data.limit, data=[], message="Database error"
        )
    except Exception as e:
        logger.exception("Unexpected error fetching Lembur list")
        return PaginatedLemburResponse(
            total=0, skip=data.skip, limit=data.limit, data=[], message=str(e)
        )

import hashlib
import uuid
from datetime import datetime
from io import BytesIO
from typing import List
from zoneinfo import ZoneInfo

import qrcode
from botocore.exceptions import ClientError
from fastapi.responses import JSONResponse, StreamingResponse
from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError
from tortoise.expressions import Q
from tortoise.transactions import in_transaction

from app.core.config import BASE_URL_FILE, QR_BASE_FOLDER, S3_BUCKET_NAME, s3_client
from app.core.logging import logger
from app.model.masterItem.itemModels import Item, Memo
from app.model.masterModel.rolesModel import User
from app.pydantic.memo.memoPydantic import (
    MemoCreate,
    MemoListResponse,
    MemoOut,
    MemoResponse,
)
from app.utils.itemFileValidate import upload_file_to_s3

now = datetime.now(ZoneInfo("Asia/Jakarta"))


def generate_md5_base(number_tiket: str, memo_id: int) -> str:
    raw = f"{number_tiket}_{memo_id}".encode("utf-8")
    return hashlib.md5(raw, usedforsecurity=False).hexdigest()


async def create_multiple_memo_service(
    items: List[MemoCreate], user_info: dict
) -> MemoListResponse:
    async with in_transaction() as transaction:
        success_count = 0
        failed_items = []

        try:
            email = user_info.get("email")
            if not email:
                return MemoListResponse(
                    total=0,
                    skip=0,
                    limit=len(items),
                    data=[],
                    status="failed",
                    message="Invalid user info",
                )

            user = await User.get_or_none(email=email)
            if not user:
                return MemoListResponse(
                    total=0,
                    skip=0,
                    limit=len(items),
                    data=[],
                    status="failed",
                    message="User not found",
                )

            logger.info("Starting to create %d memo(s)...", len(items))

            for index, item_data in enumerate(items, start=1):
                try:
                    created_at = now
                    updated_at = now

                    if item_data.barang_baru_id:
                        exists = await Item.exists(id=item_data.barang_baru_id)
                        if not exists:
                            raise ValueError(
                                f"barang_baru_id {item_data.barang_baru_id} not found"
                            )

                    memo = await Memo.create(
                        penerima=item_data.penerima,
                        penggantian=item_data.penggantian,
                        lokasi=item_data.lokasi,
                        pengirim=item_data.pengirim,
                        barang_baru_id=item_data.barang_baru_id,
                        kode_gp=item_data.kode_gp,
                        nama_barang=item_data.nama_barang,
                        barcod=item_data.barcod,
                        kondisi=item_data.kondisi,
                        created_at=created_at,
                        updated_at=updated_at,
                        qr_url="",
                        satuan=item_data.satuan,
                        number_tiket=item_data.number_tiket,
                        file_name=item_data.file_name,
                        # file_name=f"{item_data.number_tiket}_"
                        # f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                        uploader_id=user.id,
                    )

                    qr_url_target = f"{BASE_URL_FILE}/memo/{memo.id}"
                    qr = qrcode.QRCode(box_size=10, border=4)
                    qr.add_data(qr_url_target)
                    qr.make(fit=True)
                    img = qr.make_image()
                    buffer = BytesIO()
                    img.save(buffer, format="PNG")
                    buffer.seek(0)

                    if buffer.getbuffer().nbytes == 0:
                        return MemoListResponse(
                            status="failed", message="QR code generation failed"
                        )

                    md5_base = generate_md5_base(item_data.number_tiket, memo.id)
                    unique_suffix = (
                        f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_"
                        f"{uuid.uuid4().hex[:6]}"
                    )
                    s3_key = f"{QR_BASE_FOLDER}memo/{md5_base}_{unique_suffix}.png"
                    buffer.seek(0)
                    qr_url = upload_file_to_s3(buffer, S3_BUCKET_NAME, s3_key)
                    qr_filename = qr_url.split("/")[-1]
                    if not qr_url:
                        raise RuntimeError("QR upload failed")

                    memo.qr_url = qr_filename
                    await memo.save()

                    logger.info(
                        "[%d/%d] Memo ID %s created successfully.",
                        index,
                        len(items),
                        memo.id,
                    )
                    success_count += 1

                except Exception as item_error:
                    failed_items.append(
                        {"nama_barang": item_data.nama_barang, "error": str(item_error)}
                    )

            return MemoListResponse(
                total=len(items),
                skip=0,
                limit=len(items),
                data=failed_items,
                status="success" if success_count == len(items) else "partial_success",
                message=f"Created {success_count}/{len(items)} memos",
            )

        except Exception as e:
            await transaction.rollback()
            return MemoListResponse(
                total=0,
                skip=0,
                limit=len(items),
                data=[],
                status="failed",
                message=str(e),
            )


async def get_qr_file_service(file_name: str):
    s3_key = f"{QR_BASE_FOLDER}memo/{file_name}"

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

        memo = await Memo.get_or_none(qr_url=file_name)
        if memo:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "failed",
                    "message": "File not found in S3 but record exists in DB",
                    "memo": memo.id,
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


async def get_all_memos_service(data: MemoResponse) -> MemoListResponse:
    try:
        sort_order = "-" if data.sort_by.startswith("-") else ""
        sort_field = data.sort_by.lstrip("-")

        query = Memo.all()
        if data.search:
            query = query.filter(
                Q(kode_gp__icontains=data.search)
                | Q(nama_barang__icontains=data.search)
            )

        memos = (
            await query.order_by(f"{sort_order}{sort_field}")
            .offset(data.skip)
            .limit(data.limit)
            .all()
        )
        total = await query.count()

        return MemoListResponse(
            message="Memos retrieved successfully",
            total=total,
            skip=data.skip,
            limit=data.limit,
            data=[MemoOut.model_validate(memo) for memo in memos],
        )

    except (IntegrityError, OperationalError) as db_err:
        logger.error("Database error fetching memos: %s", db_err)
        return MemoListResponse(
            message="Database error",
            total=0,
            skip=data.skip,
            limit=data.limit,
            data=[],
        )
    except Exception as e:
        logger.exception("Unexpected error fetching memos")
        return MemoListResponse(
            message=str(e),
            total=0,
            skip=data.skip,
            limit=data.limit,
            data=[],
        )


async def get_memo_by_id_service(memo_id: int) -> MemoListResponse:
    try:
        memo = await Memo.get(id=memo_id)
        return MemoListResponse(
            status="success",
            message="Memo retrieved successfully",
            data=MemoOut.model_validate(memo).model_dump(),
        )
    except DoesNotExist:
        logger.warning("Memo %s not found", memo_id)
        return MemoListResponse(status="failed", message="Memo not found", data=None)
    except (IntegrityError, OperationalError) as db_err:
        logger.error("Database error fetching memo %s: %s", memo_id, db_err)
        return MemoListResponse(status="failed", message="Database error", data=None)
    except Exception as e:
        logger.exception("Unexpected error fetching memo %s", memo_id)
        return MemoListResponse(status="failed", message=str(e), data=None)

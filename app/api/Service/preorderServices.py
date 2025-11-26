from typing import Union

from tortoise.exceptions import DoesNotExist, IntegrityError, OperationalError
from tortoise.expressions import Q

from app.core.logging import logger
from app.model.masterItem.itemModels import PreOrder
from app.pydantic.preorder.preorderPydantic import (
    PreOrderBatchCreate,
    PreOrderListResponse,
    PreOrderOut,
    PreOrderResponse,
)


async def get_all_preorders_service(
    data: PreOrderResponse,
) -> Union[PreOrderListResponse, dict]:
    try:
        query = PreOrder.all()
        sort_order = "-" if data.sort_by.startswith("-") else ""
        sort_field = data.sort_by.lstrip("-")

        allowed_sort_fields = {
            "created_at",
            "updated_at",
            "nama_barang",
            "kode_preorder",
        }
        if sort_field not in allowed_sort_fields:
            logger.warning("Invalid sort field requested: %s", sort_field)
            return {"status": "error", "message": "Invalid sort field"}

        if data.search:
            query = query.filter(
                Q(nama_barang__icontains=data.search)
                | Q(kode_preorder__icontains=data.search)
                | Q(status__icontains=data.search)
            )

        total = await query.count()
        pre_order = (
            await query.order_by(f"{sort_order}{sort_field}")
            .offset(data.skip)
            .limit(data.limit)
        )

        results = [PreOrderOut.model_validate(sj) for sj in pre_order]

        logger.info(
            "Fetched %d preorders (skip=%d, limit=%d)",
            len(results),
            data.skip,
            data.limit,
        )

        return PreOrderListResponse(
            total=total, skip=data.skip, limit=data.limit, data=results
        )

    except (IntegrityError, OperationalError) as e:
        logger.error("Database error in get_all_preorders_service: %s", str(e))
        return {"status": "error", "message": "Database error"}
    except Exception as e:
        logger.exception("Unexpected error in get_all_preorders_service")
        return {"status": "error", "message": str(e)}


async def get_preorder_service(preorder_id: int) -> dict:
    try:
        preorder = await PreOrder.get(id=preorder_id)
        return PreOrderOut.model_validate(preorder)
    except DoesNotExist:
        logger.warning("PreOrder with id %s not found", preorder_id)
        return {"status": "error", "message": "PreOrder not found"}
    except (IntegrityError, OperationalError) as e:
        logger.error("Database error in get_preorder_service: %s", str(e))
        return {"status": "error", "message": "Database error"}
    except Exception as e:
        logger.exception("Unexpected error in get_preorder_service")
        return {"status": "error", "message": str(e)}


async def create_preorders_service(payload: PreOrderBatchCreate) -> dict:
    try:
        data_to_create = []
        for preorder in payload.data:
            for item in preorder.items:
                data_to_create.append(
                    PreOrder(
                        penerima=preorder.penerima,
                        jenis=preorder.jenis,
                        alamat=preorder.alamat,
                        nama=preorder.nama,
                        jumlah=item.jumlah,
                        harga=preorder.harga,
                        keterangan=preorder.keterangan,
                        number_tiket=item.number_tiket,
                        file_name=preorder.file_name,
                        # file_name=f"{item.number_tiket}_"
                        # f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                    )
                )

        await PreOrder.bulk_create(data_to_create)
        result = await PreOrder.all().order_by("-id").limit(len(data_to_create))

        logger.info("Created %d preorders", len(data_to_create))

        return {
            "status": "success",
            "created": len(data_to_create),
            "data": [PreOrderOut.model_validate(r) for r in result],
        }

    except (IntegrityError, OperationalError) as e:
        logger.error("Database error in create_preorders_service: %s", str(e))
        return {"status": "error", "message": "Database error"}
    except Exception as e:
        logger.exception("Unexpected error in create_preorders_service")
        return {"status": "error", "message": str(e)}

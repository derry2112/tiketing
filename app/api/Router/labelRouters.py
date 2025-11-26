from fastapi import APIRouter, Depends

from app.api.auth.authMiddleware import get_current_user
from app.api.Service.labelServices import (
    create_label_service,
    delete_label_service,
    get_all_label_service,
    get_label_by_id_service,
    update_label_service,
)
from app.pydantic.label.labelsPydantic import (
    LabelCreate,
    LabelResponse,
    LabelResponseId,
    LabelUpdate,
)

router_labels = APIRouter(
    prefix="/labels", tags=["Master Labels"], dependencies=[Depends(get_current_user)]
)

# user_info = {"email": "derry@example"}


@router_labels.post("/created-labels", response_model=LabelResponseId)
async def create_label_endpoint(
    data: LabelCreate, user_info: dict = Depends(get_current_user)
):
    return await create_label_service(data, modified_by=user_info["email"])


@router_labels.get("/get-all-labels", response_model=LabelResponse)
async def get_all_label_endpoint():
    return await get_all_label_service()


@router_labels.get("/{label_id}", response_model=LabelResponseId)
async def get_label_by_id_endpoint(label_id: int):
    return await get_label_by_id_service(label_id)


@router_labels.put("/{label_id}", response_model=LabelResponseId)
async def update_label_endpoint(
    label_id: int, data: LabelUpdate, user_info: dict = Depends(get_current_user)
):
    return await update_label_service(label_id, data, modified_by=user_info["email"])


@router_labels.delete("/{label_id}", response_model=LabelResponseId)
async def delete_label_endpoint(
    label_id: int, user_info: dict = Depends(get_current_user)
):
    return await delete_label_service(label_id, modified_by=user_info["email"])

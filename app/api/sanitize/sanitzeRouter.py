from fastapi import APIRouter, File, UploadFile

from app.api.sanitize.sanitizeService import validate_file

router = APIRouter()


@router.post("/sanitze", tags=["Sanitize Upload"])
async def validate_file_endpoint(file: UploadFile = File(...)):
    return await validate_file(file=file)

from fastapi import File, HTTPException, UploadFile

from app.api.sanitize.sanitizeEntity import sanitize_filename, validate_uploaded_file


async def validate_file(file: UploadFile = File(...)):

    try:
        mime_type = await validate_uploaded_file(file)
        sanitized_name = sanitize_filename(file.filename)

        return {
            "filename": sanitized_name,
            "mime_type": mime_type,
            "message": "File lolos validasi.",
        }
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validasi gagal: {str(e)}")

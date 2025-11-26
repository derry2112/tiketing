from io import BytesIO

from botocore.exceptions import NoCredentialsError

from app.core.config import S3_ENDPOINT, s3_client
from app.core.logging import logger


def upload_file_to_s3(
    file_content: BytesIO, bucket: str, key: str, content_type="image/png"
) -> str:
    try:
        file_content.seek(0)

        file_size = file_content.getbuffer().nbytes
        if file_size == 0:
            raise ValueError("File content is empty")

        s3_client.upload_fileobj(
            Fileobj=file_content,
            Bucket=bucket,
            Key=key,
            ExtraArgs={
                "ContentType": content_type,
                # "ACL": "public-read",
            },
        )

        file_url = f"{S3_ENDPOINT}/{bucket}/{key}"
        logger.info("File uploaded to S3: %s", file_url)
        return file_url

    except NoCredentialsError:
        logger.error("S3 credentials not found.")
        raise
    except Exception as e:
        logger.error("Upload failed: %s", e)
        raise

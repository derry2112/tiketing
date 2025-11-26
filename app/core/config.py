import os

import boto3
from botocore.client import Config
from dotenv import load_dotenv
from tortoise import Tortoise
from tortoise.exceptions import ConfigurationError, OperationalError

from app.core.logging import logger

# Load environment variables from .env file
load_dotenv()


# API keys
APIV = os.getenv("APIV")
APII = os.getenv("APII")
APIP = os.getenv("APIP")
API_KEY = os.getenv("API_KEY")
QR_ENDPOINT = os.getenv("QR_ENDPOINT")

# QR code folder
QR_BASE_FOLDER = "tickets/qr-codes/"
BASE_URL_FILE = "https://dev-be-ticketing.bpkpenaburjakarta.or.id/ticket/"


# AWS S3 client
s3_client = boto3.client(
    "s3",
    aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
    aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
    endpoint_url=os.getenv("S3_ENDPOINT"),
    config=Config(
        signature_version="s3",
        s3={"addressing_style": "path"},
    ),
)

S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
S3_ENDPOINT = os.getenv("S3_ENDPOINT")

# Database configuration
DATABASE_URL = (
    f"postgres://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)


# Tortoise ORM configuration
TORTOISE_ORM = {
    "connections": {"default": DATABASE_URL},
    "engine": "tortoise.backends.asyncpg",
    "client_class": "app.core.logging.LoggingDBClient",
    "apps": {
        "models": {
            "models": [
                "app.model.masterItem.itemModels",
                "app.model.masterModel.kategoriModel",
                "app.model.masterModel.priorityModel",
                "app.model.masterModel.rolesModel",
                "app.model.ticketsModel.ticketModel",
                "app.model.activityModel.activityModel",
                "app.model.weddingModel.wishesModel",
                "app.model.weddingModel.rsvpModel",
                "aerich.models",
            ],
            "default_connection": "default",
        }
    },
    "use_tz": True,
    "timezone": "Asia/Jakarta",
    # "log_queries": True,
    # "log_query_threshold": 0.1,
}


async def init_db():
    try:
        logger.debug("TORTOISE_ORM configuration: %s", TORTOISE_ORM)
        await Tortoise.init(config=TORTOISE_ORM)
        logger.info("Database connection initialized successfully.")
    except ConfigurationError as e:
        logger.error("Configuration error occurred: %s", e)
        raise
    except OperationalError as e:
        logger.error(
            "Operational error occurred while connecting to the database: %s", e
        )
        raise
    except Exception as e:
        logger.error("An unexpected error occurred: %s", e)
        raise

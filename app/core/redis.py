import os

from dotenv import load_dotenv
from redis.asyncio import Redis

load_dotenv()

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

redis_url = f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"

redis_client = Redis.from_url(redis_url, decode_responses=True)


async def check_redis():
    try:
        pong = await redis_client.ping()
        if pong:
            print("Redis is connected.")
    except Exception as e:
        print(f"Redis connection failed: {e}")


async def close_redis():
    await redis_client.close()

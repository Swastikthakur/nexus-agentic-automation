"""Redis is a best-effort wake-up signal. Database claims remain the source of truth."""
import asyncio
import logging
import os
from redis import Redis
from redis.asyncio import Redis as AsyncRedis
from redis.exceptions import RedisError

log=logging.getLogger(__name__)
QUEUE="nexus:run-wakeups"
def notify(rid):
    url=os.getenv("REDIS_URL")
    if not url: return
    try:
        with Redis.from_url(url,socket_connect_timeout=1,socket_timeout=1) as connection:
            connection.lpush(QUEUE,rid)
            connection.ltrim(QUEUE,0,1000)
    except RedisError:
        log.warning("Redis unavailable; durable polling remains active")

async def wait_for_work():
    url=os.getenv("REDIS_URL")
    if not url:
        await asyncio.sleep(1);return
    try:
        async with AsyncRedis.from_url(url,socket_connect_timeout=1,socket_timeout=2) as connection:
            await connection.brpop(QUEUE,timeout=1)
    except RedisError:
        await asyncio.sleep(1)

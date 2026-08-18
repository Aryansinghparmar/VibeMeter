import os
import logging
import redis.asyncio as aioredis
from redis.exceptions import RedisError, ConnectionError

logger = logging.getLogger(__name__)

class SafeRedisClient:
    def __init__(self):
        self.redis_host = os.getenv("REDIS_HOST", "localhost")
        self._client = None

    @property
    def client(self):
        if self._client is None:
            try:
                self._client = aioredis.Redis(
                    host=self.redis_host,
                    port=6379,
                    db=0,
                    decode_responses=True,
                )
            except Exception as e:
                logger.warning(f"Failed to initialize Redis client: {e}")
        return self._client

    async def get(self, name):
        try:
            if self.client:
                return await self.client.get(name)
        except (RedisError, ConnectionError, OSError) as e:
            logger.warning(f"Redis GET error for {name}: {e}")
        except Exception as e:
            logger.warning(f"Unexpected Redis GET error for {name}: {e}")
        return None

    async def set(self, name, value, ex=None):
        try:
            if self.client:
                return await self.client.set(name, value, ex=ex)
        except (RedisError, ConnectionError, OSError) as e:
            logger.warning(f"Redis SET error for {name}: {e}")
        except Exception as e:
            logger.warning(f"Unexpected Redis SET error for {name}: {e}")
        return None

    async def delete(self, *names):
        try:
            if self.client:
                return await self.client.delete(*names)
        except (RedisError, ConnectionError, OSError) as e:
            logger.warning(f"Redis DELETE error for {names}: {e}")
        except Exception as e:
            logger.warning(f"Unexpected Redis DELETE error for {names}: {e}")
        return 0

redis_client = SafeRedisClient()

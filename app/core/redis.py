import redis.asyncio as redis
from redis.asyncio.connection import ConnectionPool
from ..core.config import settings
import json
import logging

logger = logging.getLogger(__name__)

# Create Redis connection pool
redis_pool = ConnectionPool.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    max_connections=20
)

class RedisClient:
    def __init__(self):
        self.redis = redis.Redis(connection_pool=redis_pool)
    
    async def get(self, key: str, default=None):
        """Get a value from Redis"""
        try:
            value = await self.redis.get(key)
            if value is not None:
                try:
                    return json.loads(value)
                except json.JSONDecodeError:
                    return value
            return default
        except Exception as e:
            logger.error(f"Redis get error: {str(e)}")
            return default
    
    async def set(self, key: str, value, ex: int = None):
        """Set a value in Redis with optional expiration"""
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            return await self.redis.set(key, value, ex=ex)
        except Exception as e:
            logger.error(f"Redis set error: {str(e)}")
            return False
    
    async def delete(self, *keys):
        """Delete one or more keys from Redis"""
        try:
            return await self.redis.delete(*keys)
        except Exception as e:
            logger.error(f"Redis delete error: {str(e)}")
            return False
    
    async def geoadd(self, key: str, longitude: float, latitude: float, member: str):
        """Add a geospatial item to the specified key"""
        try:
            return await self.redis.geoadd(key, (longitude, latitude, member))
        except Exception as e:
            logger.error(f"Redis geoadd error: {str(e)}")
            return False
    
    async def georadius(self, key: str, longitude: float, latitude: float, radius: float, unit: str = "km", **kwargs):
        """Find members within a certain distance from a point"""
        try:
            return await self.redis.georadius(key, longitude, latitude, radius, unit=unit, **kwargs)
        except Exception as e:
            logger.error(f"Redis georadius error: {str(e)}")
            return []
    
    async def publish(self, channel: str, message):
        """Publish a message to a channel"""
        try:
            if isinstance(message, (dict, list)):
                message = json.dumps(message)
            return await self.redis.publish(channel, message)
        except Exception as e:
            logger.error(f"Redis publish error: {str(e)}")
            return 0

# Create a global Redis client instance
redis_client = RedisClient()

# For backward compatibility
async def get_redis() -> RedisClient:
    return redis_client

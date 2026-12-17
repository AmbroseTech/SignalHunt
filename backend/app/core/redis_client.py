import logging
from typing import Optional

import redis

from app.core.config import get_settings

logger = logging.getLogger(__name__)
_client: Optional[redis.Redis] = None


def get_redis_client() -> Optional[redis.Redis]:
    global _client
    if _client is not None:
        return _client
    settings = get_settings()
    try:
        client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=2)
        client.ping()
        _client = client
        return _client
    except Exception as exc:
        logger.warning("Redis unavailable (%s); continuing with local fallback", exc)
        return None


def check_redis_health() -> tuple[bool, str]:
    settings = get_settings()
    try:
        client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=2)
        client.ping()
        return True, "ok"
    except Exception as exc:
        return False, str(exc)

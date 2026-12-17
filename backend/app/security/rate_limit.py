"""In-memory and Redis-backed sliding-window rate limiter."""
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from app.core.redis_client import get_redis_client


class RateLimiter:
    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window_seconds: int = 60) -> None:
        now = time.time()
        redis_client = get_redis_client()
        if redis_client is not None:
            try:
                pipe = redis_client.pipeline()
                redis_key = f"rl:{key}:{int(now // window_seconds)}"
                pipe.incr(redis_key, 1)
                pipe.expire(redis_key, window_seconds + 5)
                count, _ = pipe.execute()
                if int(count) > limit:
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Rate limit exceeded. Please retry later.",
                    )
                return
            except HTTPException:
                raise
            except Exception:
                pass

        bucket = self._buckets[key]
        cutoff = now - window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please retry later.",
            )
        bucket.append(now)

    def reset(self) -> None:
        self._buckets.clear()


rate_limiter = RateLimiter()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

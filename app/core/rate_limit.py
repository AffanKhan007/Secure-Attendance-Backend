from redis import Redis

from app.core.config import settings
from app.core.exceptions import AuthorizationError


class RateLimiter:
    def __init__(self, redis_client: Redis):
        self.redis = redis_client

    def hit(self, key: str, limit: int, window_seconds: int | None = None) -> None:
        ttl = window_seconds or settings.rate_limit_window_seconds
        current = self.redis.incr(key)
        if current == 1:
            self.redis.expire(key, ttl)
        if current > limit:
            raise AuthorizationError("Rate limit exceeded")

import logging

import redis.asyncio as aioredis
from fastapi import HTTPException, Request

from shared.config import settings

logger = logging.getLogger(__name__)

# Shared Redis client — created once at module import time.
# The connection pool is reused across all requests.
redis_client: aioredis.Redis = aioredis.from_url(
    settings.redis_url,
    decode_responses=True,
    encoding="utf-8",
)


async def rate_limit_whatsapp(request: Request) -> None:
    """Allow at most 100 WhatsApp webhook requests per minute per client IP.

    Uses a Redis INCR + EXPIRE sliding-window strategy:
    - Key expires 60 seconds after the first request in a window.
    - If Redis is unreachable, the check is skipped (fail-open) so that a
      Redis outage does not take down the webhook endpoint.
    """
    client_ip: str = (
        request.client.host if request.client else "unknown"
    )
    key = f"rate_limit:whatsapp:{client_ip}"

    try:
        count: int = await redis_client.incr(key)
        if count == 1:
            # Start the 60-second window on the first request.
            await redis_client.expire(key, 60)
        if count > 100:
            logger.warning("Rate limit exceeded for IP %s (count=%d)", client_ip, count)
            raise HTTPException(status_code=429, detail="Too many requests")
    except HTTPException:
        raise
    except Exception as exc:
        # Fail open — Redis unavailability should not block legitimate traffic.
        logger.error("Rate limiter Redis error (skipping check): %s", exc)


async def rate_limit_auth(request: Request) -> None:
    """Allow at most 10 auth attempts per minute per client IP.

    Protects the Firebase token exchange endpoint from brute-force attempts.
    """
    client_ip: str = (
        request.client.host if request.client else "unknown"
    )
    key = f"rate_limit:auth:{client_ip}"

    try:
        count: int = await redis_client.incr(key)
        if count == 1:
            await redis_client.expire(key, 60)
        if count > 10:
            logger.warning(
                "Auth rate limit exceeded for IP %s (count=%d)", client_ip, count
            )
            raise HTTPException(
                status_code=429, detail="Too many authentication attempts"
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Rate limiter Redis error (skipping check): %s", exc)

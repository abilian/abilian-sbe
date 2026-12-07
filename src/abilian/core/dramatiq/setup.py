# Copyright (c) 2012-2024, Abilian SAS

from __future__ import annotations

import redis
from dramatiq.rate_limits import BucketRateLimiter
from dramatiq.rate_limits.backends import (
    RedisBackend as RateLimitRedisBackend,
    StubBackend as RateLimitStubBackend,
)
from loguru import logger

from .cli import scheduler
from .singleton import dramatiq

DEFAULT_DRAMATIQ_RATE_LIMIT_REDIS_URL = "redis://localhost:6379/0"
RATE_LIMITER = []


def init_dramatiq_engine(app) -> None:
    if dramatiq.app is not None:
        # ensure only one initialization, especially during tests
        return

    logger.debug("Setting up Dramatiq")
    logger.debug(f"SERVER_NAME: '{app.config.get('SERVER_NAME')}'")

    dramatiq.init_app(app)

    _setup_rate_limiter(app)
    _register_scheduler(app)


def _setup_rate_limiter(app) -> None:
    if app.testing:
        backend = RateLimitStubBackend()
    else:
        backend = RateLimitRedisBackend(client=_rate_limiter_redis_client(app))
    # rate limit is 6/min
    limiter = BucketRateLimiter(backend, "mail-limit", limit=6, bucket=60_000)
    RATE_LIMITER.append(limiter)


def _rate_limiter_redis_client(app) -> redis.Redis:
    redis_url = app.config.get("DRAMATIQ_RATE_LIMIT_REDIS_URL")
    if not redis_url:
        redis_url = app.config.get("DRAMATIQ_BROKER_URL")
    if not redis_url:
        redis_url = DEFAULT_DRAMATIQ_RATE_LIMIT_REDIS_URL
    logger.debug(f"Dramatiq Redis URL: '{redis_url}'")
    return redis.Redis.from_url(redis_url)


def _register_scheduler(app) -> None:
    app.cli.add_command(scheduler)

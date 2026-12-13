# Copyright (c) 2026, Abilian SAS

"""The conversion cache's cleanup, queued by the scheduler."""

from __future__ import annotations

from abilian.core.dramatiq.scheduler import crontab
from abilian.core.dramatiq.singleton import dramatiq

#: How long a conversion stays in the cache, in seconds: 30 days.
CACHE_MAX_AGE = 30 * 24 * 3600


@crontab("PERIODIC_PRUNE_CONVERSION_CACHE")
@dramatiq.actor()
def periodic_prune_conversion_cache() -> None:
    """Remove the conversions older than `CACHE_MAX_AGE`: nothing else did, and
    the cache grew with each document and each preview size."""
    # Here: the package imports this module before its converter is made.
    from . import converter

    converter.cache.prune(CACHE_MAX_AGE)

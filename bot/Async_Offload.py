"""Run blocking work off the Discord asyncio event loop."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar

T = TypeVar("T")

# Bounded pool so chart/AI/DB spikes cannot create unbounded threads.
_OFFLOAD_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="bot-offload")


async def run_blocking(func: Callable[..., T], /, *args, **kwargs) -> T:
    """Execute a synchronous callable in the shared offload pool."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        _OFFLOAD_POOL,
        lambda: func(*args, **kwargs),
    )

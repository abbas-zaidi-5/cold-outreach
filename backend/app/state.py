"""Shared mutable session state for the FastAPI process (module-level singleton)."""
from typing import Optional
import asyncio

emails: dict[str, dict] = {}
run_status: dict[str, str] = {}
sse_queues: dict[str, asyncio.Queue] = {}
current_run_id: Optional[str] = None

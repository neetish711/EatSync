import logging

from agents.memory_agent.compression import compress_stale_sessions

logger = logging.getLogger(__name__)


async def run_memory_compression() -> int:
    """Entry point for Celery task."""
    count = await compress_stale_sessions()
    logger.info("Memory compression complete: %d sessions compressed", count)
    return count

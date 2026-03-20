"""
Tracks active discussion threads to prevent infinite back-and-forth.

When a human sends a message, a new thread starts.
Each bot reply in that thread increments the counter.
Once the max depth is reached, bots stop responding to each other
(but still respond to the next human message).
"""

import time

# thread_id -> {count: int, started_at: float}
_threads: dict[str, dict] = {}

MAX_BOT_EXCHANGES = 3   # max number of bot-to-bot replies per thread
THREAD_TIMEOUT = 120    # seconds before a thread is considered dead


def start_thread(thread_id: str):
    """Call when a human sends a message — resets the exchange counter."""
    _threads[thread_id] = {"count": 0, "started_at": time.time()}


def record_bot_reply(thread_id: str):
    """Call when a bot sends a reply in this thread."""
    if thread_id not in _threads:
        return
    _threads[thread_id]["count"] += 1


def can_bot_reply(thread_id: str) -> bool:
    """Returns True if another bot-to-bot exchange is allowed."""
    if thread_id not in _threads:
        return False
    thread = _threads[thread_id]
    # Expire old threads
    if time.time() - thread["started_at"] > THREAD_TIMEOUT:
        return False
    return thread["count"] < MAX_BOT_EXCHANGES


def get_exchange_count(thread_id: str) -> int:
    if thread_id not in _threads:
        return 0
    return _threads[thread_id]["count"]

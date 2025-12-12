from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Deque, Dict


class RateLimiter:
    def __init__(self, window_seconds: int, max_calls: int):
        self.window = timedelta(seconds=window_seconds)
        self.max_calls = max_calls
        self.calls: Dict[str, Deque[datetime]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        queue = self.calls[key]
        now = datetime.utcnow()
        while queue and (now - queue[0]) > self.window:
            queue.popleft()
        if len(queue) >= self.max_calls:
            return False
        queue.append(now)
        return True



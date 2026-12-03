"""Rate-limit local audit requests without trusting client-supplied addresses."""

from collections import deque
from time import monotonic


class AuditRateLimit:
    """Track requests by client address in a bounded, fixed-size sliding window."""

    def __init__(self, requests: int = 10, seconds: int = 60):
        self.requests = requests
        self.seconds = seconds
        self.history: dict[str, deque[float]] = {}

    def admit(self, address: str) -> bool:
        """Return false when the address or the tracked-client capacity is exhausted."""
        now = monotonic()
        oldest = now - self.seconds
        for key, recent in list(self.history.items()):
            if recent[-1] <= oldest:
                del self.history[key]
        if address not in self.history and len(self.history) >= 4096:
            return False
        entries = self.history.setdefault(address, deque())
        while entries and entries[0] <= oldest:
            entries.popleft()
        if len(entries) >= self.requests:
            return False
        entries.append(now)
        return True

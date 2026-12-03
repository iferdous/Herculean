"""Pace concurrent EDGAR requests conservatively across one process."""

from threading import Lock
from time import monotonic, sleep


class RequestPacer:
    """Permit at most five request starts per second, without bursts."""

    def __init__(self, interval: float = 0.2, clock=monotonic, wait=sleep):
        self._interval = interval
        self._clock = clock
        self._wait = wait
        self._next = 0.0
        self._lock = Lock()

    def acquire(self) -> None:
        """Wait until the next permitted request start."""
        with self._lock:
            delay = self._next - self._clock()
            if delay > 0:
                self._wait(delay)
            self._next = self._clock() + self._interval


EDGAR_PACER = RequestPacer()

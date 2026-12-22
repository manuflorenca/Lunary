
import time
from typing import NamedTuple


def suspend_inclusive_clock():
    """Prefer a monotonic clock including sleep on Android, if exposed by Python."""
    clock_id = getattr(time, "CLOCK_BOOTTIME", None)
    read_clock = getattr(time, "clock_gettime", None)
    if clock_id is not None and read_clock is not None:
        try:
            read_clock(clock_id)
        except (OSError, ValueError):
            pass
        else:
            return lambda: read_clock(clock_id)
    return time.monotonic


class StudyTimer:

    def __init__(self, clock=None):
        self._clock = clock if clock is not None else time.monotonic
        self.running = False
        self.started_at = None
        self.accumulated = 0

    def start(self):
        if not self.running:
            self.started_at = self._clock()
            self.running = True

    def pause(self):
        if self.running:
            self.accumulated += max(
                0.0,
                self._clock() - self.started_at,
            )

            self.running = False
            self.started_at = None

    def reset(self):
        self.running = False
        self.started_at = None
        self.accumulated = 0

    def _elapsed_seconds(self):
        if self.running:
            return self.accumulated + max(0.0, self._clock() - self.started_at)
        return self.accumulated

    def elapsed(self):
        return int(self._elapsed_seconds())

    def remaining_seconds(self, target):
        return max(0.0, target - self._elapsed_seconds())

    def next_tick_delay(self, observed_elapsed):
        """Wait only until the next displayed second, not four polls/second.

        If work since the observed tick crossed a boundary, check again now.
        The monotonic clock remains the source of truth after a delayed wake.
        """
        if not self.running:
            return 1.0
        return max(0.0, min(1.0, observed_elapsed + 1 - self._elapsed_seconds()))

    @staticmethod
    def format_time(seconds):
        seconds = max(0, int(seconds))
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        return f"{minutes:02d}:{seconds:02d}"


class FocusState(NamedTuple):
    """Read-only display data. No clock, database handle or mutable session."""
    subject: str
    mode: str
    status: str
    seconds: int
    target: int | None
    recovery_id: str | None = None

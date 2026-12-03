
import time


class StudyTimer:

    def __init__(self):
        self.running = False
        self.started_at = None
        self.accumulated = 0

    def start(self):
        if not self.running:
            self.started_at = time.monotonic()
            self.running = True

    def pause(self):
        if self.running:
            self.accumulated += (
                time.monotonic() - self.started_at
            )

            self.running = False
            self.started_at = None

    def reset(self):
        self.running = False
        self.started_at = None
        self.accumulated = 0

    def elapsed(self):
        if self.running:
            return int(
                self.accumulated
                + time.monotonic()
                - self.started_at
            )

        return int(self.accumulated)

    @staticmethod
    def format_time(seconds):
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        return f"{minutes:02d}:{seconds:02d}"

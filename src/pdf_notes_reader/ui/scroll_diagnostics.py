"""Records backward jumps of the reader so a jump seen on another computer can be explained.

A jump is the vertical scroll value moving back by more than a third of the viewport in one change.
Each one is appended to ``.local-data/scroll-jumps.log`` (per computer, never synced) with the Python
call stack that moved the scroll bar (only the event loop when the user scrolled), the reader state,
and the last input events (wheel, native gestures, keys) before it.
"""

from __future__ import annotations

import time
import traceback
from collections import deque
from datetime import datetime
from pathlib import Path

MAX_LOG_BYTES = 256 * 1024
RECENT_INPUTS = 12


class ScrollJumpRecorder:
    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self._last_value: int | None = None
        self._inputs: deque[str] = deque(maxlen=RECENT_INPUTS)
        self.jumps = 0

    def reset(self, value: int | None = None) -> None:
        """Forget the last position: a new document or zoom starts a new scroll range."""
        self._last_value = value

    def note_input(self, text: str) -> None:
        self._inputs.append(f"{time.monotonic():.3f} {text}")

    def value_changed(self, value: int, viewport_height: int, state: str) -> bool:
        previous, self._last_value = self._last_value, value
        if previous is None or previous - value <= max(120, viewport_height // 3):
            return False
        self.jumps += 1
        stack = "".join(traceback.format_stack()[:-2][-14:])
        lines = [
            f"=== {datetime.now().isoformat(timespec='seconds')}  scroll {previous} -> {value} (viewport {viewport_height})",
            f"state: {state}",
            f"now: {time.monotonic():.3f}",
            "recent input:",
            *(f"  {entry}" for entry in self._inputs),
            "stack:",
            stack,
        ]
        self._append("\n".join(lines) + "\n")
        return True

    def _append(self, text: str) -> None:
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            if self.log_path.exists() and self.log_path.stat().st_size > MAX_LOG_BYTES:
                self.log_path.replace(self.log_path.with_suffix(".old.log"))
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(text)
        except OSError:
            pass  # diagnostics must never disturb reading

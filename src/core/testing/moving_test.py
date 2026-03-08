"""
Динамическое тестирование (клавиша u).
Цель перемещается из (0.25, 0.25) в (0.75, 0.75) за 5 секунд.
"""

from __future__ import annotations

import numpy as np

from src.config import MOVING_TEST_DURATION_SEC, MOVING_TEST_START, MOVING_TEST_END
from src.core.testing.base_test import BaseTest


class MovingTest(BaseTest):

    def __init__(self, screen_w: int, screen_h: int) -> None:
        super().__init__(screen_w, screen_h)
        self._duration = MOVING_TEST_DURATION_SEC
        sx, sy = MOVING_TEST_START
        ex, ey = MOVING_TEST_END
        self._start = (int(screen_w * sx), int(screen_h * sy))
        self._end = (int(screen_w * ex), int(screen_h * ey))

    def update(self, frame: np.ndarray, elapsed_time: float) -> bool:
        if elapsed_time > self._duration:
            return True

        progress = min(elapsed_time / self._duration, 1.0)
        cx = int(self._start[0] + (self._end[0] - self._start[0]) * progress)
        cy = int(self._start[1] + (self._end[1] - self._start[1]) * progress)

        self.current_target = (cx, cy)
        self._draw_target(frame, (cx, cy), 1)
        return False

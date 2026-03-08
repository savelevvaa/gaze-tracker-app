"""
Статическое тестирование по квадрату (клавиша t).
4 цели по углам квадрата, каждая показывается 3 секунды.
"""

from __future__ import annotations

import numpy as np

from src.config import SQUARE_TEST_POSITIONS, STATIC_TEST_TARGET_DURATION_SEC
from src.core.testing.base_test import BaseTest


class SquareTest(BaseTest):

    def __init__(self, screen_w: int, screen_h: int) -> None:
        super().__init__(screen_w, screen_h)
        self._positions = SQUARE_TEST_POSITIONS
        self._duration = STATIC_TEST_TARGET_DURATION_SEC
        self._circle_index = 0

    def update(self, frame: np.ndarray, elapsed_time: float) -> bool:
        if self._circle_index >= len(self._positions):
            return True

        if elapsed_time >= self._duration * self._circle_index:
            pos = self._positions[self._circle_index]
            h, w = frame.shape[:2]
            cx = int(pos[0] * w)
            cy = int(pos[1] * h)
            self.current_target = (pos[0], pos[1])
            self._draw_target(frame, (cx, cy), self._circle_index + 1)

        if elapsed_time >= (self._circle_index + 1) * self._duration:
            self._circle_index += 1

        return self._circle_index >= len(self._positions)

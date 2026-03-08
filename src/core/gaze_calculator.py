"""
Расчёт координат взгляда: линейная интерполяция, MA-сглаживание, EXP-сглаживание, радиус.
Полностью воспроизводит алгоритм из оригинального tracker.py:calculate_gaze().
"""

from __future__ import annotations

from collections import deque
from statistics import mean

import numpy as np

from src.config import MIN_GAZE_RADIUS, MAX_GAZE_RADIUS
from src.models.gaze_data import GazeResult


class GazeCalculator:

    def __init__(
        self,
        screen_w: int,
        screen_h: int,
        ma_threshold: float,
        ma_width: int,
        exp_alpha: float,
    ) -> None:
        self.screen_w = screen_w
        self.screen_h = screen_h

        self._smooth_x: deque[float] = deque(maxlen=ma_width)
        self._smooth_y: deque[float] = deque(maxlen=ma_width)
        self._smooth_threshold = ma_threshold

        self._alpha = exp_alpha
        self._exp_x: int | None = None
        self._exp_y: int | None = None

    def calculate(
        self,
        left_eye_center,
        right_eye_center,
        left_top_x: float,
        left_top_y: float,
        right_bottom_x: float,
        right_bottom_y: float,
    ) -> GazeResult:
        """Рассчитывает координаты взгляда по текущим позициям зрачков и калибровке."""

        pos_x = (left_eye_center.x + right_eye_center.x) / 2
        pos_y = (left_eye_center.y + right_eye_center.y) / 2

        dx = right_bottom_x - left_top_x
        dy = right_bottom_y - left_top_y
        if abs(dx) < 1e-9 or abs(dy) < 1e-9:
            return GazeResult(
                x=self.screen_w // 2,
                y=self.screen_h // 2,
                radius=MIN_GAZE_RADIUS,
                is_on_screen=True,
            )

        frame_pos_x = (pos_x - left_top_x) * self.screen_w / dx
        frame_pos_y = (pos_y - left_top_y) * self.screen_h / dy

        # MA-сглаживание
        if len(self._smooth_x) == self._smooth_x.maxlen:
            median_x = mean(self._smooth_x)
            median_y = mean(self._smooth_y)
            if (
                abs(frame_pos_x - median_x) > self.screen_w * self._smooth_threshold
                or abs(frame_pos_y - median_y) > self.screen_h * self._smooth_threshold
            ):
                self._smooth_x.clear()
                self._smooth_y.clear()

        self._smooth_x.append(frame_pos_x)
        self._smooth_y.append(frame_pos_y)

        smooth_x = int(mean(self._smooth_x))
        smooth_y = int(mean(self._smooth_y))

        # EXP-сглаживание
        if self._exp_x is None:
            self._exp_x = smooth_x
            self._exp_y = smooth_y
        else:
            self._exp_x = int(self._alpha * smooth_x + (1 - self._alpha) * self._exp_x)
            self._exp_y = int(self._alpha * smooth_y + (1 - self._alpha) * self._exp_y)

        # Радиус зоны взгляда
        std_x = np.std(list(self._smooth_x))
        std_y = np.std(list(self._smooth_y))
        spread = np.sqrt(std_x**2 + std_y**2)
        radius = int(spread / 2)
        radius = max(MIN_GAZE_RADIUS, min(radius, MAX_GAZE_RADIUS))

        final_x = self._exp_x
        final_y = self._exp_y
        on_screen = 0 <= final_x <= self.screen_w and 0 <= final_y <= self.screen_h

        return GazeResult(
            x=final_x,
            y=final_y,
            radius=radius,
            is_on_screen=on_screen,
            raw_x=frame_pos_x,
            raw_y=frame_pos_y,
        )

    def reset(self) -> None:
        self._smooth_x.clear()
        self._smooth_y.clear()
        self._exp_x = None
        self._exp_y = None

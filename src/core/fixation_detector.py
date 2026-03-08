"""
Обнаружение фиксаций взгляда: определяет моменты, когда пользователь
удерживает взгляд в ограниченной области экрана дольше минимального времени.
Воспроизводит алгоритм из оригинального tracker.py:calculate_fixation().
"""

from __future__ import annotations

import time

import numpy as np
from scipy.spatial import distance as dist

from src.config import FIXATION_MIN_DURATION_SEC, FIXATION_AREA_RADIUS_PX
from src.models.gaze_data import FixationRecord


class FixationDetector:

    def __init__(self) -> None:
        self._current_fixation: tuple[int, int] | None = None
        self._fixation_start: float | None = None
        self._gaze_points: list[tuple[int, int]] = []
        self._is_fixating: bool = False

    @property
    def is_fixating(self) -> bool:
        """True, если сейчас зафиксировано длительное удержание взгляда."""
        return self._is_fixating

    def update(self, gaze_x: int, gaze_y: int, screen_w: int, screen_h: int) -> FixationRecord | None:
        """
        Обновляет детектор фиксаций.
        Возвращает FixationRecord при завершении фиксации, иначе None.
        """
        current_time = time.time()
        current_gaze = (gaze_x, gaze_y)

        if not (0 <= gaze_x <= screen_w and 0 <= gaze_y <= screen_h):
            return None

        if self._current_fixation is None:
            self._current_fixation = current_gaze
            self._fixation_start = current_time
            self._gaze_points = []
            self._is_fixating = False
            return None

        distance = dist.euclidean(current_gaze, self._current_fixation)
        duration = current_time - self._fixation_start

        if distance <= FIXATION_AREA_RADIUS_PX:
            self._gaze_points.append(current_gaze)
            if duration >= FIXATION_MIN_DURATION_SEC:
                self._is_fixating = True
            return None

        # Взгляд вышел за радиус — фиксация может быть завершена
        record = None
        if duration >= FIXATION_MIN_DURATION_SEC and self._gaze_points:
            record = self._finalize_fixation(duration)

        self._reset_current()
        return record

    def reset(self) -> None:
        self._reset_current()

    def _reset_current(self) -> None:
        self._current_fixation = None
        self._fixation_start = None
        self._gaze_points = []
        self._is_fixating = False

    def _finalize_fixation(self, duration: float) -> FixationRecord:
        x_coords = [p[0] for p in self._gaze_points]
        y_coords = [p[1] for p in self._gaze_points]

        mean_x = np.mean(x_coords)
        mean_y = np.mean(y_coords)

        distances = [
            np.sqrt((x - mean_x) ** 2 + (y - mean_y) ** 2)
            for x, y in self._gaze_points
        ]

        variance = float(np.var(distances))
        std_dev = float(np.std(distances))
        radius = max(distances)

        return FixationRecord(
            mean_x=int(mean_x),
            mean_y=int(mean_y),
            radius=int(radius),
            duration=duration,
            variance=variance,
            std_dev=std_dev,
        )

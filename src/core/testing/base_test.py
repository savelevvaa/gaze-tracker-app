"""
Абстрактный базовый класс для всех режимов тестирования.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import cv2
import numpy as np

from src.config import TARGET_RADIUS_SCALE


class BaseTest(ABC):

    def __init__(self, screen_w: int, screen_h: int) -> None:
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.aim_radius = int(screen_w * TARGET_RADIUS_SCALE)
        self.current_target: tuple[int, int] | None = None

    @abstractmethod
    def update(self, frame: np.ndarray, elapsed_time: float) -> bool:
        """
        Обновляет состояние теста и рисует UI на кадре.
        Возвращает True, если тест завершён.
        """

    def get_current_target(self) -> tuple[int, int] | None:
        return self.current_target

    def _draw_target(self, frame: np.ndarray, center: tuple[int, int], number: int) -> None:
        cv2.circle(frame, center, self.aim_radius, (0, 255, 0), 2)
        cv2.putText(
            frame,
            str(number),
            (center[0] - 10, center[1] + 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2,
        )

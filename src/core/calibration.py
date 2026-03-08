"""
Трёхточечная калибровка трекера.
Управляет стадиями калибровки и вычисляет опорные координаты зрачков.
"""

from __future__ import annotations

from statistics import mean

import cv2

from src.models.state import CalibrationStage
from src.utils.logger import log


class Calibrator:

    def __init__(self, screen_w: int, screen_h: int) -> None:
        self.screen_w = screen_w
        self.screen_h = screen_h

        self.stage = CalibrationStage.CENTER

        self.left_top_x: float | None = None
        self.left_top_y: float | None = None
        self.right_bottom_x: float | None = None
        self.right_bottom_y: float | None = None

        self._nose_calib_x: list[float] = []
        self._nose_calib_y: list[float] = []
        self.nose_calib_mean_x: int | None = None
        self.nose_calib_mean_y: int | None = None

    @property
    def is_done(self) -> bool:
        return self.stage == CalibrationStage.DONE

    def reset(self) -> None:
        self.stage = CalibrationStage.CENTER
        self.left_top_x = None
        self.left_top_y = None
        self.right_bottom_x = None
        self.right_bottom_y = None
        self._nose_calib_x.clear()
        self._nose_calib_y.clear()
        self.nose_calib_mean_x = None
        self.nose_calib_mean_y = None
        log("Калибровка сброшена", "INFO", "calibration")

    def process_space_press(
        self,
        left_eye_center,
        right_eye_center,
        nose,
        cam_frame_w: int,
        cam_frame_h: int,
        cam_offset_x: int,
        cam_offset_y: int,
    ) -> CalibrationStage:
        """Обрабатывает нажатие пробела на текущей стадии калибровки."""

        if self.stage == CalibrationStage.CENTER:
            self.stage = self.stage.next()
            log("Калибровка: центр зафиксирован", "INFO", "calibration")

        elif self.stage == CalibrationStage.LEFT_TOP:
            self.left_top_x, self.left_top_y = self._get_pupil_midpoint(
                left_eye_center, right_eye_center
            )
            self._nose_calib_x.append(nose.x)
            self._nose_calib_y.append(nose.y)
            self.stage = self.stage.next()
            log("Калибровка: левый верхний угол зафиксирован", "INFO", "calibration")

        elif self.stage == CalibrationStage.RIGHT_BOTTOM:
            self.right_bottom_x, self.right_bottom_y = self._get_pupil_midpoint(
                left_eye_center, right_eye_center
            )
            self._nose_calib_x.append(nose.x)
            self._nose_calib_y.append(nose.y)

            self.nose_calib_mean_x = int(
                mean(self._nose_calib_x) * cam_frame_w + cam_offset_x
            )
            self.nose_calib_mean_y = int(
                mean(self._nose_calib_y) * cam_frame_h + cam_offset_y
            )

            self.stage = CalibrationStage.DONE
            log("Калибровка завершена", "SUCCESS", "calibration")

        return self.stage

    def draw_ui(self, frame, cam_frame_w: int = 0, cam_frame_h: int = 0) -> None:
        """Рисует калибровочные точки и инструкции на кадре."""
        cx = self.screen_w // 2
        cy = self.screen_h // 2

        cv2.circle(frame, (cx, cy), 2, (0, 0, 255), 2)

        if self.stage == CalibrationStage.CENTER:
            cv2.circle(frame, (cx, cy), 10, (0, 0, 255), 10)
            cv2.putText(
                frame,
                "look at CENTER and press SPACE",
                (30, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.3,
                (0, 200, 0),
                2,
            )

        elif self.stage == CalibrationStage.LEFT_TOP:
            cv2.circle(frame, (10, 10), 10, (0, 0, 255), 10)
            cv2.putText(
                frame,
                "look at UPPER LEFT and press SPACE",
                (30, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.3,
                (0, 200, 0),
                2,
            )

        elif self.stage == CalibrationStage.RIGHT_BOTTOM:
            cv2.circle(
                frame,
                (self.screen_w - 10, self.screen_h - 10),
                10,
                (0, 0, 255),
                10,
            )
            cv2.putText(
                frame,
                "look at BOTTOM RIGHT and press SPACE",
                (30, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.3,
                (0, 200, 0),
                2,
            )

    @staticmethod
    def _get_pupil_midpoint(left_eye_center, right_eye_center) -> tuple[float, float]:
        mid_x = (left_eye_center.x + right_eye_center.x) / 2
        mid_y = (left_eye_center.y + right_eye_center.y) / 2
        return mid_x, mid_y

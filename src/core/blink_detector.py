"""
Обнаружение морганий через метрику EAR (Eye Aspect Ratio).
Воспроизводит алгоритм из оригинального tracker.py:EAR() + calculate_EAR().
"""

from __future__ import annotations

from scipy.spatial import distance as dist

from src.config import EAR_BLINK_THRESHOLD, EAR_CONSEC_FRAMES


class BlinkDetector:

    def __init__(self) -> None:
        self.blink_count: int = 0
        self._eye_closed_frames: int = 0

    def update(
        self,
        left_eye_landmarks: list[tuple[float, float]],
        right_eye_landmarks: list[tuple[float, float]],
    ) -> int:
        """Обновляет детектор морганий и возвращает текущий счётчик."""
        left_ear = self._calculate_ear(left_eye_landmarks)
        right_ear = self._calculate_ear(right_eye_landmarks)
        avg_ear = (left_ear + right_ear) / 2.0

        if avg_ear < EAR_BLINK_THRESHOLD:
            self._eye_closed_frames += 1
        else:
            if self._eye_closed_frames >= EAR_CONSEC_FRAMES:
                self.blink_count += 1
            self._eye_closed_frames = 0

        return self.blink_count

    @staticmethod
    def _calculate_ear(eye_landmarks: list[tuple[float, float]]) -> float:
        """EAR для одного глаза: (A + B) / (2 * C)."""
        if len(eye_landmarks) < 6:
            return 0.3  # безопасное значение «открытого глаза»
        a = dist.euclidean(eye_landmarks[1], eye_landmarks[5])
        b = dist.euclidean(eye_landmarks[2], eye_landmarks[4])
        c = dist.euclidean(eye_landmarks[0], eye_landmarks[3])
        if c < 1e-6:
            return 0.0
        return (a + b) / (2.0 * c)

    def reset(self) -> None:
        self.blink_count = 0
        self._eye_closed_frames = 0

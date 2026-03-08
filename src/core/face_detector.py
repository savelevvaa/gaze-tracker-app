"""
Обёртка над MediaPipe FaceMesh для обнаружения лица и получения landmarks.
"""

from __future__ import annotations

import mediapipe as mp
import numpy as np

from src.utils.logger import log


class FaceDetector:

    def __init__(self) -> None:
        self._face_mesh = mp.solutions.face_mesh.FaceMesh(refine_landmarks=True)
        log("FaceMesh инициализирован", "INFO", "face_detector")

    def detect(self, rgb_frame: np.ndarray):
        """
        Обрабатывает RGB-кадр и возвращает landmarks первого обнаруженного лица.
        Возвращает None, если лицо не обнаружено.
        """
        output = self._face_mesh.process(rgb_frame)
        if output.multi_face_landmarks:
            return output.multi_face_landmarks[0].landmark
        return None

    def close(self) -> None:
        self._face_mesh.close()

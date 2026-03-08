"""
Управление веб-камерой: подключение, захват кадров, сканирование разрешений.
"""

from __future__ import annotations

import time

import cv2
import numpy as np
from screeninfo import get_monitors

from src.config import (
    CAMERA_OPEN_TIMEOUT_SEC,
    SCAN_RESOLUTIONS,
)
from src.utils.logger import log


class CameraManager:

    def __init__(self) -> None:
        self._cap: cv2.VideoCapture | None = None
        self._window_name = "Eye tracker"

    @property
    def is_opened(self) -> bool:
        return self._cap is not None and self._cap.isOpened()

    def show_loader(self, screen_w: int, screen_h: int) -> None:
        """Чёрное окно с текстом 'loading, wait...' по центру основного монитора."""
        primary = next((m for m in get_monitors() if m.is_primary), get_monitors()[0])
        loader = np.zeros((screen_h, screen_w, 3), dtype=np.uint8)

        text = "loading, wait..."
        font = cv2.FONT_HERSHEY_SIMPLEX
        text_size = cv2.getTextSize(text, font, 1, 2)[0]
        tx = (screen_w - text_size[0]) // 2
        ty = (screen_h - text_size[1]) // 2 + 20

        cv2.putText(loader, text, (tx, ty), font, 1, (255, 255, 255), 2, cv2.LINE_AA)

        x = (primary.width // 2) - (screen_w // 2)
        y = (primary.height // 2) - (screen_h // 2)

        cv2.namedWindow(self._window_name)
        cv2.moveWindow(self._window_name, x, y)
        cv2.imshow(self._window_name, loader)
        cv2.waitKey(1)

    def open(
        self,
        port: int,
        use_dshow: bool,
        cam_resolution: str | None,
        screen_w: int,
        screen_h: int,
    ) -> bool:
        """
        Открывает камеру. Показывает loader пока идёт подключение.
        Возвращает True при успешном подключении.
        """
        self.show_loader(screen_w, screen_h)

        backend = cv2.CAP_DSHOW if use_dshow else cv2.CAP_ANY
        self._cap = cv2.VideoCapture(port, backend)

        if cam_resolution:
            w, h = map(int, cam_resolution.split("x"))
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)

        start = time.time()
        while not self._cap.isOpened():
            if time.time() - start > CAMERA_OPEN_TIMEOUT_SEC:
                log("Ошибка подключения к камере (timeout)", "ERROR", "camera")
                cv2.destroyWindow(self._window_name)
                self._cap = None
                return False

        actual_w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        log(f"Камера открыта: {actual_w}x{actual_h}", "SUCCESS", "camera")
        return True

    def read_frame(self) -> tuple[bool, np.ndarray | None]:
        if self._cap is None:
            return False, None
        success, frame = self._cap.read()
        return success, frame

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        cv2.destroyAllWindows()
        log("Камера освобождена", "INFO", "camera")

    @staticmethod
    def get_supported_resolutions(port: int) -> tuple[list[str], str]:
        """
        Сканирует поддерживаемые разрешения камеры (только Windows, DirectShow).
        Возвращает (supported_resolutions, default_resolution).
        """
        cap = cv2.VideoCapture(port, cv2.CAP_DSHOW)
        if not cap.isOpened():
            log(f"Не удалось открыть камеру {port} для сканирования", "ERROR", "camera")
            return [], "не известно"

        default_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        default_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        default_res = f"{default_w}x{default_h}"

        supported = []
        for w, h in SCAN_RESOLUTIONS:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
            actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            if (actual_w, actual_h) == (w, h):
                supported.append(f"{w}x{h}")

        cap.release()
        supported.sort(
            key=lambda r: int(r.split("x")[0]) * int(r.split("x")[1]),
            reverse=True,
        )

        log(f"Разрешение по умолчанию: {default_res}", "INFO", "camera")
        log(f"Доступные разрешения: {supported}", "INFO", "camera")
        return supported, default_res

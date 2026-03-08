"""
Управление сессией испытания: создание папок, буферизация данных, запись при завершении.
Заменяет разбросанный по tracker.py код работы с файловой системой.
"""

from __future__ import annotations

import os

import cv2
import numpy as np

from src.models.gaze_data import GazeRecord, FixationRecord
from src.utils.file_io import (
    ensure_directory,
    write_gaze_records,
    write_fixation_records,
    write_resolution_file,
)
from src.config import SESSION_IMAGE_JPEG_QUALITY
from src.utils.logger import log


class Session:
    """
    Инкапсулирует создание папки для одного испытания
    и буферизацию данных (gaze + fixation) в памяти.
    Метод flush() записывает всё на диск.
    """

    def __init__(self, base_folder: str, prefix: str = ""):
        self.base_folder = base_folder
        self._counter = 0
        self._folder_name = f"{prefix}gazeTracktion{self._counter}"

        while os.path.exists(os.path.join(self.base_folder, self._folder_name)):
            self._counter += 1
            self._folder_name = f"{prefix}gazeTracktion{self._counter}"

        self._full_path = os.path.join(self.base_folder, self._folder_name)
        ensure_directory(self._full_path)

        self._gaze_records: list[GazeRecord] = []
        self._fixation_records: list[FixationRecord] = []
        self._flushed = False

        log(f"Создана сессия: {self._folder_name}", "INFO", "session")

    @property
    def folder_name(self) -> str:
        return self._folder_name

    @property
    def folder_path(self) -> str:
        return self._full_path

    @property
    def counter(self) -> int:
        return self._counter

    def add_gaze_record(self, record: GazeRecord) -> None:
        self._gaze_records.append(record)

    def add_fixation_record(self, record: FixationRecord) -> None:
        self._fixation_records.append(record)

    def save_resolution(self, width: int, height: int) -> None:
        write_resolution_file(
            os.path.join(self._full_path, "res.txt"), width, height
        )

    def save_image(self, image: np.ndarray) -> None:
        path = os.path.join(self._full_path, "image.jpg")
        cv2.imwrite(path, image, [cv2.IMWRITE_JPEG_QUALITY, SESSION_IMAGE_JPEG_QUALITY])
        log(f"Изображение сохранено: {path}", "INFO", "session")

    def flush(self) -> None:
        """Записывает все буферизованные данные на диск."""
        if self._flushed:
            return

        if self._gaze_records:
            gaze_path = os.path.join(
                self._full_path, f"gaze{self._counter}.txt"
            )
            write_gaze_records(gaze_path, self._gaze_records)

        if self._fixation_records:
            fix_path = os.path.join(
                self._full_path, f"fix{self._counter}.txt"
            )
            write_fixation_records(fix_path, self._fixation_records)

        self._flushed = True
        log(
            f"Данные сессии записаны: {len(self._gaze_records)} gaze, "
            f"{len(self._fixation_records)} fixation",
            "SUCCESS",
            "session",
        )

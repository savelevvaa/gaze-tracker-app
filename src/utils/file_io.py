"""
Утилиты файлового ввода-вывода: буферизированная запись данных взгляда и фиксаций.
Формат файлов совместим с оригинальным приложением (без заголовков CSV).
"""

from __future__ import annotations

import os
import re
from typing import TYPE_CHECKING

from src.utils.logger import log

if TYPE_CHECKING:
    from src.models.gaze_data import GazeRecord, FixationRecord


def ensure_directory(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def get_folder_number(path: str) -> int | None:
    """Извлекает номер из имени папки (gazeTracktionN)."""
    match = re.search(r"gazeTracktion(\d+)", path)
    return int(match.group(1)) if match else None


def write_gaze_records(filepath: str, records: list[GazeRecord]) -> None:
    """Записывает все GazeRecord в файл одним блоком."""
    try:
        with open(filepath, "w") as f:
            for r in records:
                if r.target_x is not None and r.target_y is not None:
                    f.write(
                        f"{r.x},{r.y},{r.radius},{r.target_x},{r.target_y},"
                        f"{r.timestamp},{r.time_str}\n"
                    )
                else:
                    f.write(
                        f"{r.x},{r.y},{r.radius},{r.timestamp},{r.time_str}\n"
                    )
        log(f"Записано {len(records)} записей взгляда в {filepath}", "SUCCESS", "file_io")
    except OSError as e:
        log(f"Ошибка записи {filepath}: {e}", "ERROR", "file_io")


def write_fixation_records(filepath: str, records: list[FixationRecord]) -> None:
    """Записывает все FixationRecord в файл одним блоком."""
    try:
        with open(filepath, "w") as f:
            for r in records:
                f.write(
                    f"{r.mean_x},{r.mean_y},{r.radius},"
                    f"{r.duration},{r.variance},{r.std_dev}\n"
                )
        log(f"Записано {len(records)} фиксаций в {filepath}", "SUCCESS", "file_io")
    except OSError as e:
        log(f"Ошибка записи {filepath}: {e}", "ERROR", "file_io")


def write_resolution_file(filepath: str, width: int, height: int) -> None:
    try:
        with open(filepath, "w") as f:
            f.write(f"({width},{height})")
    except OSError as e:
        log(f"Ошибка записи {filepath}: {e}", "ERROR", "file_io")


def read_resolution_file(filepath: str) -> tuple[int, int] | None:
    """Читает res.txt и возвращает (width, height) или None."""
    try:
        with open(filepath, "r") as f:
            content = f.read().strip()
        w, h = map(int, content.strip("()").split(","))
        return w, h
    except (FileNotFoundError, ValueError) as e:
        log(f"Не удалось прочитать {filepath}: {e}", "WARNING", "file_io")
        return None

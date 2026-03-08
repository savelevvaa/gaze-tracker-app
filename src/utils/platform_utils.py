"""
Кросс-платформенные утилиты: иконки, DirectShow, определение ОС.
"""

from __future__ import annotations

import os
import sys
import cv2

from src.config import IS_WINDOWS, IS_MACOS, ICON_ICO_PATH, ICON_PNG_PATH


def get_icon_ico_path() -> str:
    return _resource_path(ICON_ICO_PATH)


def get_icon_png_path() -> str:
    return _resource_path(ICON_PNG_PATH)


def get_dshow_flag() -> int | None:
    """Возвращает cv2.CAP_DSHOW на Windows, None на других платформах."""
    if IS_WINDOWS:
        return cv2.CAP_DSHOW
    return None


def default_dshow_enabled() -> bool:
    return IS_WINDOWS


def dshow_available() -> bool:
    return IS_WINDOWS


def _resource_path(relative_path: str) -> str:
    """Поддержка PyInstaller: ищет ресурсы в папке _MEIPASS или рабочей директории."""
    base = getattr(sys, "_MEIPASS", os.getcwd())
    return os.path.join(base, relative_path)

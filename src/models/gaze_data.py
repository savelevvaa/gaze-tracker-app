"""
Dataclass-ы для структурированного хранения данных взгляда и фиксаций.
Заменяют строковое форматирование и прямую запись f-строк в файлы.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class GazeRecord:
    """Одна запись взгляда (один кадр)."""
    x: int
    y: int
    radius: int
    timestamp: int
    time_str: str
    target_x: int | None = None
    target_y: int | None = None


@dataclass(slots=True)
class FixationRecord:
    """Одна зарегистрированная фиксация."""
    mean_x: int
    mean_y: int
    radius: int
    duration: float
    variance: float
    std_dev: float


@dataclass
class GazeResult:
    """Результат расчёта взгляда на одном кадре."""
    x: int
    y: int
    radius: int
    is_on_screen: bool
    raw_x: float = 0.0
    raw_y: float = 0.0

"""
Конечный автомат трекера: перечисления состояний и стадий калибровки.
Заменяет хаотичные булевы флаги (testing, testingX, testingMove, calibrated, focused, ...).
"""

from enum import Enum, auto


class TrackerState(Enum):
    """Основные состояния трекера."""
    INITIALIZING = auto()
    CALIBRATING = auto()
    TRACKING = auto()
    TESTING_SQUARE = auto()
    TESTING_CROSS = auto()
    TESTING_MOVING = auto()
    PICTURE_COUNTDOWN = auto()
    PICTURE_TEST = auto()
    FINISHED = auto()


class CalibrationStage(Enum):
    """Стадии калибровки (3 точки)."""
    CENTER = 0
    LEFT_TOP = 1
    RIGHT_BOTTOM = 2
    DONE = 3

    def next(self) -> "CalibrationStage":
        members = list(CalibrationStage)
        idx = members.index(self)
        if idx + 1 < len(members):
            return members[idx + 1]
        return self

"""
Единый модуль логирования для всего приложения.
Заменяет три дублированных метода log() из оригинальных скриптов.
"""

import datetime
import colorama

colorama.init()

_COLORS = {
    "INFO": colorama.Fore.CYAN,
    "WARNING": colorama.Fore.YELLOW,
    "ERROR": colorama.Fore.RED,
    "SUCCESS": colorama.Fore.GREEN,
}


def log(message: str, level: str = "INFO", source: str = "NA") -> None:
    now = datetime.datetime.now().strftime("%H:%M:%S")
    color = _COLORS.get(level, colorama.Fore.WHITE)
    print(f"{color}[{now}] [{level}] ({source}) {message}{colorama.Style.RESET_ALL}")

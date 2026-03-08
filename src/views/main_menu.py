"""
Окно главного меню — визуально идентично оригиналу.
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable

from PIL import Image, ImageTk

from src.config import MAIN_WINDOW_SIZE
from src.utils.platform_utils import get_icon_png_path
from src.views.base_window import BaseWindow


class MainMenuWindow(BaseWindow):

    def __init__(
        self,
        root: tk.Tk,
        on_test_tracker: Callable,
        on_apply_tracker: Callable,
        on_charts: Callable,
        on_exit: Callable,
    ) -> None:
        self._root = root
        self._on_test_tracker = on_test_tracker
        self._on_apply_tracker = on_apply_tracker
        self._on_charts = on_charts
        self._on_exit = on_exit

        self._frame: tk.Frame | None = None
        self._icon_image: ImageTk.PhotoImage | None = None

    def show(self) -> None:
        self._root.title("Система отслеживания взгляда")
        self._root.protocol("WM_DELETE_WINDOW", self._on_exit)
        self.center_window(self._root, *MAIN_WINDOW_SIZE)

        self._frame = tk.Frame(self._root)

        # Иконка
        img = Image.open(get_icon_png_path())
        img = img.resize((88, 88))
        self._icon_image = ImageTk.PhotoImage(img)
        tk.Label(self._frame, image=self._icon_image).pack()

        # Заголовок
        tk.Label(self._frame, text="Главное меню трэкера", font=("Helvetica", 18)).pack(pady=20)

        self.create_separator(self._frame)

        # Кнопки
        tk.Button(self._frame, text="Испытать трекер", command=self._on_test_tracker).pack(
            pady=5, fill="x"
        )
        tk.Button(self._frame, text="Применить трекер", command=self._on_apply_tracker).pack(
            pady=5, fill="x"
        )
        tk.Button(self._frame, text="Графики", command=self._on_charts).pack(
            pady=5, fill="x"
        )

        self.create_separator(self._frame)

        tk.Button(self._frame, text="Завершить работу", command=self._on_exit).pack(pady=10)

        self._frame.pack(padx=25, pady=(25, 25), fill="x", expand=False)

    def hide(self) -> None:
        self._root.withdraw()

    def destroy(self) -> None:
        if self._frame:
            self._frame.destroy()
            self._frame = None

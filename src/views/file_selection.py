"""
Окно выбора папки и файла изображения (Применить трекер).
"""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Callable

from src.config import FILE_SELECTION_WINDOW_SIZE
from src.views.base_window import BaseWindow
from src.views.help_window import HelpWindow


class FileSelectionWindow(BaseWindow):

    def __init__(
        self,
        root: tk.Tk,
        folder_path: tk.StringVar,
        file_path: tk.StringVar,
        on_back: Callable,
        on_forward: Callable,
    ) -> None:
        self._root = root
        self._folder_path = folder_path
        self._file_path = file_path
        self._on_back = on_back
        self._on_forward = on_forward
        self._window: tk.Toplevel | None = None

    def show(self) -> None:
        self._root.withdraw()
        self._file_path.set("файл не выбран")

        self._window = tk.Toplevel()
        self._window.protocol("WM_DELETE_WINDOW", self._close)
        self._window.title("Применение трекера")
        self.center_window(self._window, *FILE_SELECTION_WINDOW_SIZE)

        frame = tk.Frame(self._window)

        tk.Label(frame, text="Выбор каталога и файлов", font=("Helvetica", 18)).pack(pady=20)
        self.create_separator(frame)

        tk.Label(frame, text="Выбирите папку для сохранения отслеживания:").pack(
            anchor="w", pady=(10, 2)
        )
        tk.Button(frame, text="Обзор каталогов", command=self._choose_folder).pack(
            anchor="w", pady=2
        )

        tk.Label(frame, text="Выберите изображение (*.jpg, *.png):").pack(
            anchor="w", pady=(10, 2)
        )
        tk.Button(frame, text="Выбрать изображение", command=self._choose_file).pack(
            anchor="w", pady=(2, 10)
        )

        self.create_separator(frame)

        tk.Label(frame, textvariable=self._folder_path, wraplength=400, justify="left").pack(
            anchor="w", pady=(10, 2)
        )
        tk.Label(frame, textvariable=self._file_path, wraplength=400, justify="left").pack(
            anchor="w", pady=(2, 10)
        )

        self.create_separator(frame)

        bottom = tk.Frame(self._window)
        tk.Button(bottom, text="Назад в главное меню", command=self._close).pack(
            side="left", padx=(0, 20)
        )
        tk.Button(bottom, text="Открыть справку", command=self._open_help).pack(
            side="left", padx=(20, 20)
        )
        tk.Button(bottom, text="Далее", command=self._check_and_forward).pack(
            side="right", padx=(20, 0)
        )

        frame.pack(padx=25, pady=(10, 10), fill="x", expand=False)
        bottom.pack(padx=25, pady=(10, 25))

    def _close(self) -> None:
        if self._window:
            self._window.destroy()
            self._window = None
        self._on_back()

    def _choose_folder(self) -> None:
        selected = filedialog.askdirectory(initialdir=self._folder_path.get())
        if selected:
            self._folder_path.set(selected)

    def _choose_file(self) -> None:
        selected = filedialog.askopenfilename(initialdir=os.getcwd())
        if selected:
            self._file_path.set(selected)

    def _check_and_forward(self) -> None:
        if self._folder_path.get() == "путь не выбран":
            messagebox.showwarning(
                "Предупреждение",
                "Вы не выбрали папку, в которой будет сохранен результат отслеживания",
            )
            return
        if self._file_path.get() == "файл не выбран":
            messagebox.showwarning(
                "Предупреждение",
                "Вы не выбрали изображение для отслеживания",
            )
            return
        if self._window:
            self._window.destroy()
            self._window = None
        self._on_forward()

    def _open_help(self) -> None:
        if self._window:
            HelpWindow(self._window)

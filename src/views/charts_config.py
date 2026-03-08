"""
Окно конфигурации графиков — визуально идентично оригиналу.
"""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk, filedialog
from typing import Callable

from src.config import (
    CHARTS_WINDOW_SIZE,
    ALPHA_BG_OPTIONS,
    ALPHA_GAZE_OPTIONS,
    DEFAULT_ALPHA_BG,
    DEFAULT_ALPHA_GAZE,
)
from src.utils.file_io import read_resolution_file
from src.utils.logger import log
from src.views.base_window import BaseWindow


class ChartsConfigWindow(BaseWindow):

    def __init__(
        self,
        root: tk.Tk,
        folder_path: tk.StringVar,
        test_folder_path: tk.StringVar,
        on_back: Callable,
        on_build_chart: Callable[[dict], None],
    ) -> None:
        self._root = root
        self._folder_path = folder_path
        self._test_folder_path = test_folder_path
        self._on_back = on_back
        self._on_build_chart = on_build_chart

        self._window: tk.Toplevel | None = None
        self._dynamic_frame: ttk.Frame | None = None
        self._chart_button: tk.Button | None = None
        self._selected_chart = tk.IntVar(value=1)

        # Переменные для настроек графика
        self._entry_title = tk.StringVar()
        self._entry_xlabel = tk.StringVar()
        self._entry_ylabel = tk.StringVar()
        self._fix_chart = tk.BooleanVar(value=False)
        self._alpha_bg_list: ttk.Combobox | None = None
        self._alpha_gaze_list: ttk.Combobox | None = None

    def show(self) -> None:
        self._root.withdraw()

        self._window = tk.Toplevel()
        self._window.protocol("WM_DELETE_WINDOW", self._close)
        self._window.title("Построение графиков")
        self.center_window(self._window, *CHARTS_WINDOW_SIZE, y_offset=-100)

        frame = tk.Frame(self._window)

        tk.Label(frame, text="Конфигуратор построения графиков", font=("Helvetica", 18)).pack(
            pady=20
        )
        self.create_separator(frame)

        tk.Label(frame, text="Выбирите папку испытания:").pack(anchor="w", pady=(10, 2))
        tk.Button(frame, text="Обзор каталогов", command=self._choose_folder).pack(
            anchor="w", pady=2
        )
        tk.Label(frame, textvariable=self._test_folder_path, wraplength=400, justify="left").pack(
            anchor="w", pady=(10, 2)
        )

        self.create_separator(frame)

        ttk.Radiobutton(
            frame,
            text="Диаграмма рассеивания",
            variable=self._selected_chart,
            value=1,
            command=self._update_ui,
        ).pack(anchor="w", pady=2)
        ttk.Radiobutton(
            frame,
            text="Тепловая карта",
            variable=self._selected_chart,
            value=2,
            command=self._update_ui,
        ).pack(anchor="w", pady=2)
        ttk.Radiobutton(
            frame,
            text="Гистограмма радиуса зоны взгляда",
            variable=self._selected_chart,
            value=3,
            command=self._update_ui,
        ).pack(anchor="w", pady=2)

        self.create_separator(frame)

        self._dynamic_frame = ttk.Frame(self._window)
        self._update_ui()

        bottom = tk.Frame(self._window)
        tk.Button(bottom, text="Назад в главное меню", command=self._close).pack(
            side="left", padx=(0, 20)
        )
        self._chart_button = tk.Button(
            bottom, text="Получить график", command=self._build_chart
        )
        self._chart_button.pack(side="right", padx=(20, 0))
        self._chart_button.configure(state=tk.DISABLED)

        frame.pack(padx=25, pady=(10, 2), fill="x", expand=False)
        self._dynamic_frame.pack(padx=25, fill="x", expand=False)
        bottom.pack(padx=25, pady=(10, 25))

    def _close(self) -> None:
        if self._window:
            self._window.destroy()
            self._window = None
        self._test_folder_path.set("путь не выбран")
        self._on_back()

    def _choose_folder(self) -> None:
        selected = filedialog.askdirectory(initialdir=self._folder_path.get())
        if selected:
            self._test_folder_path.set(selected)
            self._update_ui()

    def _update_ui(self) -> None:
        if not self._dynamic_frame:
            return
        for w in self._dynamic_frame.winfo_children():
            w.destroy()

        path = self._test_folder_path.get()
        if path == "путь не выбран":
            ttk.Label(self._dynamic_frame, text="Виберете каталог с испытанием").pack(
                anchor="w", pady=5
            )
            self.create_separator(self._dynamic_frame)
            self._resize_window()
            return

        has_gaze = any(
            f.startswith("gaze") and f.endswith(".txt") for f in os.listdir(path)
        )

        if not has_gaze:
            log("Данные взгляда в папке отсутствуют", "WARNING", "GUI")
            ttk.Label(self._dynamic_frame, text="Данные взгляда в папке отсутствуют").pack(
                anchor="w", pady=5
            )
            self.create_separator(self._dynamic_frame)
            self._resize_window()
            return

        if self._chart_button:
            self._chart_button.configure(state=tk.NORMAL)
        log("В папке обнаружены данные взгляда (gazeX.txt)", "INFO", "GUI")

        chart_type = self._selected_chart.get()

        if chart_type == 1:
            self._entry_title.set("Визуализация данных взгляда пользователя на изображение")
            self._entry_xlabel.set("Х координаты по ширине")
            self._entry_ylabel.set("Y координаты по высоте")
        elif chart_type == 2:
            self._entry_title.set("Тепловая карта взгляда пользователя на изображение")
            self._entry_xlabel.set("Х координаты по ширине")
            self._entry_ylabel.set("Y координаты по высоте")
        else:
            self._entry_title.set("Распределение радиусов точек взгляда")
            self._entry_xlabel.set("Радиус (пиксели)")
            self._entry_ylabel.set("Частота")

        label_map = {
            1: "Заголовок для диаграммы распределения:",
            2: "Заголовок для тепловой карты:",
            3: "Заголовок для гистограммы радиусов:",
        }

        ttk.Label(self._dynamic_frame, text=label_map[chart_type]).pack(anchor="w", pady=2)
        ttk.Entry(self._dynamic_frame, textvariable=self._entry_title).pack(
            anchor="w", pady=(2, 5), fill="x"
        )
        ttk.Label(self._dynamic_frame, text="Наименование оси абсцисс:").pack(anchor="w", pady=2)
        ttk.Entry(self._dynamic_frame, textvariable=self._entry_xlabel).pack(
            anchor="w", pady=(2, 5), fill="x"
        )
        ttk.Label(self._dynamic_frame, text="Наименование оси ординат:").pack(anchor="w", pady=2)
        ttk.Entry(self._dynamic_frame, textvariable=self._entry_ylabel).pack(
            anchor="w", pady=(2, 10), fill="x"
        )

        if chart_type == 1:
            has_fix = any(
                f.startswith("fix") and f.endswith(".txt") for f in os.listdir(path)
            )
            if has_fix:
                self._fix_chart.set(False)
                tk.Checkbutton(
                    self._dynamic_frame,
                    text="Построить график с фиксациями взгляда",
                    variable=self._fix_chart,
                ).pack(anchor="w", pady=2)

            tk.Label(self._dynamic_frame, text="Непрозрачность фонового изображения:").pack(
                anchor="w", pady=2
            )
            self._alpha_bg_list = ttk.Combobox(self._dynamic_frame, values=ALPHA_BG_OPTIONS)
            self._alpha_bg_list.pack(pady=2, fill="x")
            self._alpha_bg_list.set(DEFAULT_ALPHA_BG)

            tk.Label(self._dynamic_frame, text="Непрозрачность точек взгляда:").pack(
                anchor="w", pady=2
            )
            self._alpha_gaze_list = ttk.Combobox(self._dynamic_frame, values=ALPHA_GAZE_OPTIONS)
            self._alpha_gaze_list.pack(pady=(2, 10), fill="x")
            self._alpha_gaze_list.set(DEFAULT_ALPHA_GAZE)

        self.create_separator(self._dynamic_frame)
        self._resize_window()

    def _resize_window(self) -> None:
        if not self._window:
            return
        self._window.update_idletasks()
        content_h = self._window.winfo_reqheight()
        extra = 0
        for w in self._window.winfo_children():
            if w.winfo_ismapped():
                try:
                    info = w.pack_info()
                    pady = info.get("pady", 0)
                    if isinstance(pady, tuple):
                        pady = pady[0]
                    extra += int(pady) * 2
                except Exception:
                    pass
        new_h = max(content_h + extra, CHARTS_WINDOW_SIZE[1])
        self._window.geometry(f"{CHARTS_WINDOW_SIZE[0]}x{new_h}")

    def _build_chart(self) -> None:
        path = self._test_folder_path.get()
        res_path = os.path.join(path, "res.txt")
        res = read_resolution_file(res_path)
        if res is None:
            log("Файл res.txt не найден", "WARNING", "GUI")
            return

        width, height = res
        chart_type = self._selected_chart.get()

        params: dict = {
            "chart_type": chart_type,
            "folder_path": path,
            "width": width,
            "height": height,
            "title": self._entry_title.get(),
            "xlabel": self._entry_xlabel.get(),
            "ylabel": self._entry_ylabel.get(),
        }

        if chart_type == 1:
            try:
                params["fixations"] = self._fix_chart.get()
            except Exception:
                params["fixations"] = False
            params["alpha_bg"] = float(self._alpha_bg_list.get()) if self._alpha_bg_list else DEFAULT_ALPHA_BG
            params["alpha_gaze"] = float(self._alpha_gaze_list.get()) if self._alpha_gaze_list else DEFAULT_ALPHA_GAZE

        self._on_build_chart(params)

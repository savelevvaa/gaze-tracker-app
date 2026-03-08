"""
Окно конфигурации запуска трекера — визуально идентично оригиналу.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable

import cv2
import screeninfo

from src.config import (
    CONFIG_WINDOW_SIZE,
    AVAILABLE_CAMERAS,
    STANDARD_RESOLUTIONS,
    AVAILABLE_TIMINGS,
    MA_THRESHOLD_OPTIONS,
    MA_WIDTH_OPTIONS,
    EXP_ALPHA_OPTIONS,
    DEFAULT_MA_THRESHOLD,
    DEFAULT_MA_WIDTH,
    DEFAULT_EXP_ALPHA,
    SIZE_FACTORS,
    IS_WINDOWS,
)
from src.core.camera import CameraManager
from src.core.tracker_engine import TrackerConfig
from src.views.base_window import BaseWindow
from src.views.help_window import HelpWindow
from src.utils.logger import log


class TrackerConfigWindow(BaseWindow):

    def __init__(
        self,
        root: tk.Tk,
        picture_test: bool,
        file_path: str | None,
        folder_path: str,
        on_back: Callable,
        on_start: Callable[[TrackerConfig], None],
    ) -> None:
        self._root = root
        self._picture_test = picture_test
        self._file_path = file_path
        self._folder_path = folder_path
        self._on_back = on_back
        self._on_start = on_start

        self._window: tk.Toplevel | None = None
        self._first_check_cam = False

        # Переменные для виджетов
        self._cameraslist: ttk.Combobox | None = None
        self._reslist: ttk.Combobox | None = None
        self._fixation = tk.BooleanVar(value=False)
        self._blink = tk.BooleanVar(value=False)
        self._fast = tk.BooleanVar(value=IS_WINDOWS)
        self._set_res = tk.BooleanVar(value=False)
        self._set_reslist: ttk.Combobox | None = None
        self._supported_resolutions: list[str] = ["не известно"]
        self._default_resolution = "не известно"
        self._timelist: ttk.Combobox | None = None
        self._ma_smooth = tk.BooleanVar(value=False)
        self._malist: ttk.Combobox | None = None
        self._ma_width_list: ttk.Combobox | None = None
        self._exp_smooth = tk.BooleanVar(value=False)
        self._explist: ttk.Combobox | None = None
        self._make_charts = tk.BooleanVar(value=True)
        self._make_scatter = tk.BooleanVar(value=True)
        self._make_heatmap = tk.BooleanVar(value=True)

    def show(self) -> None:
        self._root.withdraw()
        self._first_check_cam = False

        self._window = tk.Toplevel()
        self._window.protocol("WM_DELETE_WINDOW", self._close)
        self._window.title("Конфигурация запуска трекера")
        self.center_window(self._window, *CONFIG_WINDOW_SIZE, y_offset=-50)

        frame = tk.Frame(self._window)

        tk.Label(frame, text="Выберите конфигурацию запуска трекера", font=("Helvetica", 18)).pack(
            pady=20
        )
        self.create_separator(frame)

        # Камера
        tk.Label(frame, text="Порт камеры (0-2 или др.):").pack(anchor="w", pady=(10, 2))
        self._cameraslist = ttk.Combobox(frame, values=AVAILABLE_CAMERAS)
        self._cameraslist.pack(pady=2, fill="x")
        self._cameraslist.set(AVAILABLE_CAMERAS[0])

        # Разрешение
        if self._picture_test and self._file_path:
            resolutions, img_shape = self._calculate_resized_sizes()
            tk.Label(
                frame,
                text=(
                    f"Разрешение окна (90%, 80% и 50% от монитора) "
                    f"(ориг. изображение {img_shape[0]}x{img_shape[1]}):"
                ),
            ).pack(anchor="w", pady=2)
            self._reslist = ttk.Combobox(frame, values=resolutions, state="readonly")
            self._reslist.pack(pady=2, fill="x")
            self._reslist.set(resolutions[0])
        else:
            tk.Label(frame, text="Разрешение окна:").pack(anchor="w", pady=2)
            self._reslist = ttk.Combobox(frame, values=STANDARD_RESOLUTIONS, state="readonly")
            self._reslist.pack(pady=2, fill="x")
            self._reslist.set(STANDARD_RESOLUTIONS[0])

        # Чекбоксы
        fix_cb = tk.Checkbutton(frame, text="Отслеживать фиксации взгляда", variable=self._fixation)
        fix_cb.pack(anchor="w", pady=2)
        blink_cb = tk.Checkbutton(frame, text="Отслеживать моргания", variable=self._blink)
        blink_cb.pack(anchor="w", pady=2)

        fast_cb = tk.Checkbutton(
            frame,
            text="Режим DirectShow (быстрое подключение, низкая производительность)",
            variable=self._fast,
        )
        fast_cb.pack(anchor="w", pady=(2, 2))
        if not IS_WINDOWS:
            fast_cb.configure(state=tk.DISABLED)

        # Разрешение камеры
        set_res_cb = tk.Checkbutton(
            frame,
            text="Настроить разрешение камеры:",
            variable=self._set_res,
            command=self._toggle_res,
        )
        set_res_cb.pack(anchor="w", pady=2)

        tk.Label(frame, text="Доступные для казанной камеры разрешения:").pack(
            anchor="w", pady=2, padx=20
        )
        self._set_reslist = ttk.Combobox(frame, values=self._supported_resolutions)
        self._set_reslist.pack(pady=(2, 10), padx=20, fill="x")
        self._set_reslist.set(self._supported_resolutions[0])
        self._set_reslist.configure(state=tk.DISABLED)

        if not IS_WINDOWS:
            set_res_cb.configure(state=tk.DISABLED)

        self.create_separator(frame)

        # Время
        tk.Label(frame, text="Время проведения испытания (сек.):").pack(anchor="w", pady=(10, 2))
        self._timelist = ttk.Combobox(frame, values=AVAILABLE_TIMINGS)
        self._timelist.pack(pady=2, fill="x")
        self._timelist.set(AVAILABLE_TIMINGS[0])

        # MA сглаживание
        ma_cb = tk.Checkbutton(
            frame,
            text="Настроить MA сглаживание для координат зоны взгляда",
            variable=self._ma_smooth,
            command=self._toggle_smooth,
        )
        ma_cb.pack(anchor="w", pady=2)

        tk.Label(frame, text="Значение порогового коэффициента сброса сглаживания для MA:").pack(
            anchor="w", pady=2, padx=20
        )
        self._malist = ttk.Combobox(frame, values=MA_THRESHOLD_OPTIONS)
        self._malist.pack(pady=2, padx=20, fill="x")
        self._malist.set(DEFAULT_MA_THRESHOLD)
        self._malist.configure(state=tk.DISABLED)

        tk.Label(frame, text="Ширина скользящего окна:").pack(anchor="w", pady=2, padx=20)
        self._ma_width_list = ttk.Combobox(frame, values=MA_WIDTH_OPTIONS)
        self._ma_width_list.pack(pady=2, padx=20, fill="x")
        self._ma_width_list.set(DEFAULT_MA_WIDTH)
        self._ma_width_list.configure(state=tk.DISABLED)

        # EXP сглаживание
        exp_cb = tk.Checkbutton(
            frame,
            text="Настроить EXP сглаживание для перемещения зоны взгляда",
            variable=self._exp_smooth,
            command=self._toggle_smooth,
        )
        exp_cb.pack(anchor="w", pady=2)

        tk.Label(frame, text="Значение коэффициента сглаживания для EXP:").pack(
            anchor="w", pady=2, padx=20
        )
        self._explist = ttk.Combobox(frame, values=EXP_ALPHA_OPTIONS)
        self._explist.pack(pady=(2, 10), padx=20, fill="x")
        self._explist.set(DEFAULT_EXP_ALPHA)
        self._explist.configure(state=tk.DISABLED)

        self.create_separator(frame)

        # Графики
        charts_cb = tk.Checkbutton(
            frame, text="Построить графики", variable=self._make_charts, command=self._toggle_charts
        )
        charts_cb.pack(anchor="w", pady=2)

        self._scatter_cb = tk.Checkbutton(
            frame, text="Построить диаграмму рассеивания", variable=self._make_scatter
        )
        self._scatter_cb.pack(anchor="w", pady=2, padx=20)
        self._heatmap_cb = tk.Checkbutton(
            frame, text="Построить тепловую карту", variable=self._make_heatmap
        )
        self._heatmap_cb.pack(anchor="w", pady=(2, 10), padx=20)

        self.create_separator(frame)

        # Блокировка при пробном запуске
        if not self._picture_test:
            self._make_charts.set(False)
            self._make_scatter.set(False)
            self._make_heatmap.set(False)
            charts_cb.configure(state=tk.DISABLED)
            self._scatter_cb.configure(state=tk.DISABLED)
            self._heatmap_cb.configure(state=tk.DISABLED)
            self._timelist.configure(state=tk.DISABLED)
            ma_cb.configure(state=tk.DISABLED)
            exp_cb.configure(state=tk.DISABLED)

        # Кнопка запуска
        style = ttk.Style()
        style.configure("Custom.TButton", background="green")
        ttk.Button(
            frame, text="Запустить трекер", style="Custom.TButton", command=self._start
        ).pack(pady=(10, 2), fill="x")

        # Нижние кнопки
        bottom = tk.Frame(self._window)
        tk.Button(bottom, text="Назад в главное меню", command=self._close).pack(
            side="left", padx=20, expand=True
        )
        tk.Button(bottom, text="Открыть справку", command=self._open_help).pack(
            side="right", padx=20, expand=True
        )

        frame.pack(padx=25, pady=(10, 8), fill="x", expand=False)
        bottom.pack(padx=25, pady=(2, 15), fill="x", expand=False)

    def _close(self) -> None:
        if self._window:
            self._window.destroy()
            self._window = None
        self._on_back()

    def _start(self) -> None:
        try:
            camera_port = int(self._cameraslist.get())
        except (ValueError, TypeError):
            messagebox.showerror("Ошибка", "Некорректный порт камеры")
            return

        cam_res = None
        if self._set_res.get() and self._set_reslist:
            val = self._set_reslist.get()
            if val != "не известно":
                cam_res = val

        config = TrackerConfig(
            camera_port=camera_port,
            resolution=self._reslist.get(),
            cam_resolution=cam_res,
            use_dshow=self._fast.get(),
            fixation_enabled=self._fixation.get(),
            blink_enabled=self._blink.get(),
            picture_test=self._picture_test,
            folder_path=self._folder_path,
            file_path=self._file_path if self._picture_test else None,
            duration=int(self._timelist.get()),
            ma_threshold=float(self._malist.get()),
            ma_width=int(self._ma_width_list.get()),
            exp_alpha=float(self._explist.get()),
        )

        self._on_start(config)

    def _toggle_charts(self) -> None:
        state = tk.NORMAL if self._make_charts.get() else tk.DISABLED
        self._scatter_cb.configure(state=state)
        self._heatmap_cb.configure(state=state)

    def _toggle_smooth(self) -> None:
        s1 = tk.NORMAL if self._ma_smooth.get() else tk.DISABLED
        s2 = tk.NORMAL if self._exp_smooth.get() else tk.DISABLED
        self._malist.configure(state=s1)
        self._ma_width_list.configure(state=s1)
        self._explist.configure(state=s2)

    def _toggle_res(self) -> None:
        if not self._first_check_cam:
            messagebox.showinfo(
                "Информация",
                "Подождите пока будут получены все возможные разрешения работы вашей камеры",
            )
            try:
                port = int(self._cameraslist.get())
            except (ValueError, TypeError):
                messagebox.showerror("Ошибка", "Некорректный порт камеры")
                return
            self._supported_resolutions, self._default_resolution = (
                CameraManager.get_supported_resolutions(port)
            )
            if not self._supported_resolutions:
                self._supported_resolutions = ["не известно"]
                self._default_resolution = "не известно"
            self._first_check_cam = True

        state = tk.NORMAL if self._set_res.get() else tk.DISABLED
        self._set_reslist.configure(state=state, values=self._supported_resolutions)
        if self._default_resolution in self._supported_resolutions:
            self._set_reslist.set(self._default_resolution)
        elif self._supported_resolutions:
            self._set_reslist.set(self._supported_resolutions[0])

    def _open_help(self) -> None:
        if self._window:
            HelpWindow(self._window)

    def _calculate_resized_sizes(self) -> tuple[list[str], tuple[int, int]]:
        image = cv2.imread(self._file_path)
        if image is None:
            raise ValueError("Ошибка: не удалось загрузить изображение!")

        img_h, img_w = image.shape[:2]
        screen = screeninfo.get_monitors()[0]
        screen_w, screen_h = screen.width, screen.height

        img_is_wider = img_w > img_h
        screen_max = screen_w if img_is_wider else screen_h

        results = []
        for factor in SIZE_FACTORS:
            new_main = int(screen_max * factor)
            aspect = img_h / img_w if img_is_wider else img_w / img_h

            if img_is_wider:
                nw = new_main
                nh = int(nw * aspect)
            else:
                nh = new_main
                nw = int(nh * aspect)
            results.append(f"{nw}x{nh}")

        return results, (img_w, img_h)

    @property
    def make_charts(self) -> bool:
        return self._make_charts.get()

    @property
    def make_scatter(self) -> bool:
        return self._make_scatter.get()

    @property
    def make_heatmap(self) -> bool:
        return self._make_heatmap.get()

    @property
    def fixation_enabled(self) -> bool:
        return self._fixation.get()

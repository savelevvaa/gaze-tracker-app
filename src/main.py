"""
Точка входа приложения Gaze Tracker App v2.0.
Создаёт корневое окно tkinter и запускает AppController.
"""

import os
import sys
import tkinter as tk

from PIL import Image, ImageTk

# Добавляем корень проекта в PYTHONPATH для корректных импортов
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import messagebox

from src.utils.logger import log
from src.utils.platform_utils import get_icon_ico_path, get_icon_png_path
from src.views.main_menu import MainMenuWindow
from src.views.tracker_config import TrackerConfigWindow
from src.views.file_selection import FileSelectionWindow
from src.views.charts_config import ChartsConfigWindow
from src.core.tracker_engine import TrackerEngine, TrackerConfig, SessionResult
from src.charts.scatter_plot import ScatterPlotChart
from src.charts.heatmap import HeatmapChart
from src.charts.histogram import HistogramChart


class AppController:
    """
    Координатор приложения. Управляет навигацией между окнами
    и связывает GUI с бизнес-логикой.
    Заменяет монолитный EyeTrackerApp (God Object).
    """

    def __init__(self, root: tk.Tk) -> None:
        self._root = root
        log("Приложение трекера взгляда запускается", "INFO", "GUI")

        # Иконка
        try:
            self._root.iconbitmap(get_icon_ico_path())
        except Exception:
            pass
        try:
            icon = Image.open(get_icon_png_path())
            icon = ImageTk.PhotoImage(icon)
            self._root.wm_iconphoto(True, icon)
        except Exception:
            pass

        # Пути
        tests_folder = os.path.join(os.getcwd(), "tests")
        os.makedirs(tests_folder, exist_ok=True)

        self._folder_path = tk.StringVar(value=tests_folder)
        self._test_folder_path = tk.StringVar(value="путь не выбран")
        self._file_path = tk.StringVar(value="файл не выбран")

        # Состояние
        self._picture_test = False
        self._tracker_engine: TrackerEngine | None = None
        self._pending_engine: TrackerEngine | None = None
        self._tracker_config_window: TrackerConfigWindow | None = None

        # Показать главное меню
        self._show_main_menu()

    def _show_main_menu(self) -> None:
        self._root.deiconify()
        self._picture_test = False
        self._file_path.set("файл не выбран")

        self._main_menu = MainMenuWindow(
            self._root,
            on_test_tracker=self._on_test_tracker,
            on_apply_tracker=self._on_apply_tracker,
            on_charts=self._on_charts,
            on_exit=self._close_application,
        )
        self._main_menu.show()
        log("GUI запущен", "INFO", "GUI")

    def _on_test_tracker(self) -> None:
        self._picture_test = False
        self._main_menu.hide()
        self._show_tracker_config()

    def _on_apply_tracker(self) -> None:
        self._main_menu.hide()
        self._file_selection = FileSelectionWindow(
            self._root,
            self._folder_path,
            self._file_path,
            on_back=self._back_to_main,
            on_forward=self._on_file_selected,
        )
        self._file_selection.show()

    def _on_file_selected(self) -> None:
        self._picture_test = True
        self._show_tracker_config()

    def _on_charts(self) -> None:
        self._main_menu.hide()
        self._charts_config = ChartsConfigWindow(
            self._root,
            self._folder_path,
            self._test_folder_path,
            on_back=self._back_to_main,
            on_build_chart=self._build_chart,
        )
        self._charts_config.show()

    def _show_tracker_config(self) -> None:
        file_path = self._file_path.get() if self._picture_test else None
        self._tracker_config_window = TrackerConfigWindow(
            self._root,
            picture_test=self._picture_test,
            file_path=file_path,
            folder_path=self._folder_path.get(),
            on_back=self._back_to_main,
            on_start=self._start_tracker,
        )
        self._tracker_config_window.show()

    def _start_tracker(self, config: TrackerConfig) -> None:
        log("Трекер запускается", "INFO", "GUI")
        self._tracker_engine = TrackerEngine(config)
        self._pending_engine = self._tracker_engine
        # Выходим из mainloop, чтобы главный поток освободился для OpenCV-окон.
        # На macOS cv2.namedWindow/imshow/waitKey требуют главного потока.
        self._root.quit()

    def run_pending_engine(self) -> bool:
        """Запускает отложенный движок трекера прямо в главном потоке.
        Возвращает True, если движок был запущен; False — если ничего не было запланировано
        (т.е. mainloop завершился по причине закрытия приложения).
        """
        if self._pending_engine is None:
            return False

        engine = self._pending_engine
        self._pending_engine = None

        engine.start()  # блокирует главный поток — OpenCV GUI работает корректно

        log("Трекер завершил работу", "INFO", "GUI")
        result = engine.get_result()
        self._tracker_engine = None

        # Откладываем обработку результатов на момент, когда mainloop снова активен.
        # plt.show() внутри _handle_tracker_result должен вызываться из работающего
        # tkinter event loop, иначе на macOS происходит segfault при cleanup NSWindow.
        if result:
            self._root.after(0, lambda r=result: self._handle_tracker_result(r))

        return True

    def _handle_tracker_result(self, result: SessionResult) -> None:
        cfg = self._tracker_config_window

        if cfg and cfg.make_charts and self._picture_test:
            folder = os.path.join(self._folder_path.get(), result.folder_name)

            if cfg.make_scatter:
                log("Начинается построение диаграммы рассеивания данных взгляда", "INFO", "GUI")
                ScatterPlotChart.plot_pictures(
                    folder_path=folder,
                    width=result.width,
                    height=result.height,
                    fixations=cfg.fixation_enabled,
                )

            if cfg.make_heatmap:
                log("Начинается построение тепловой карты данных взгляда", "INFO", "GUI")
                HeatmapChart.plot(
                    folder_path=folder,
                    width=result.width,
                    height=result.height,
                )

            if cfg.make_scatter or cfg.make_heatmap:
                messagebox.showinfo(
                    "Информация",
                    f"Графики сохранены в корневой папке испытания:\n{folder}",
                )

        if result and result.tested:
            folder = os.path.join(self._folder_path.get(), result.folder_name)
            log("Начинается построение диаграммы рассеивания по тестовым данным", "INFO", "GUI")
            fixations = cfg.fixation_enabled if cfg else False
            ScatterPlotChart.plot_testing(
                folder_path=folder,
                width=result.width,
                height=result.height,
                fixations=fixations,
            )
        elif result and result.tested_moving:
            folder = os.path.join(self._folder_path.get(), result.folder_name)
            log("Начинается построение диаграммы рассеивания по тестовым данным", "INFO", "GUI")
            fixations = cfg.fixation_enabled if cfg else False
            ScatterPlotChart.plot_testing_moving(
                folder_path=folder,
                width=result.width,
                height=result.height,
                fixations=fixations,
                heatmap=True,
            )

    def _build_chart(self, params: dict) -> None:
        chart_type = params["chart_type"]
        fp = params["folder_path"]
        w = params["width"]
        h = params["height"]
        title = params["title"]
        xlabel = params["xlabel"]
        ylabel = params["ylabel"]

        if chart_type == 1:
            ScatterPlotChart.plot_pictures(
                folder_path=fp,
                width=w,
                height=h,
                fixations=params.get("fixations", False),
                alpha_bg=params.get("alpha_bg", 0.2),
                alpha_gaze=params.get("alpha_gaze", 0.05),
                title=title,
                xlable=xlabel,
                ylable=ylabel,
            )
        elif chart_type == 2:
            HeatmapChart.plot(
                folder_path=fp,
                width=w,
                height=h,
                title=title,
                xlable=xlabel,
                ylable=ylabel,
            )
        elif chart_type == 3:
            HistogramChart.plot(
                folder_path=fp,
                title=title,
                xlable=xlabel,
                ylable=ylabel,
            )

    def _back_to_main(self) -> None:
        self._root.deiconify()

    def _close_application(self) -> None:
        if self._tracker_engine:
            self._tracker_engine.request_stop()
        self._pending_engine = None
        self._root.destroy()


def main():
    root = tk.Tk()
    controller = AppController(root)
    while True:
        root.mainloop()
        # mainloop вернулся: либо запрошен запуск трекера, либо приложение закрыто
        if not controller.run_pending_engine():
            break


if __name__ == "__main__":
    main()

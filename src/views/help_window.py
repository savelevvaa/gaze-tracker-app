"""
Окно справки по работе трекера.
"""

from __future__ import annotations

import tkinter as tk

from src.config import HELP_WINDOW_SIZE


class HelpWindow:

    def __init__(self, parent: tk.Tk | tk.Toplevel) -> None:
        self._window = tk.Toplevel(parent)
        self._window.title("Справка по работе трекера")
        w, h = HELP_WINDOW_SIZE
        self._window.geometry(f"{w}x{h}")
        self._window.resizable(True, True)
        self._build_ui()

    def _build_ui(self) -> None:
        outer = tk.Frame(self._window, padx=16, pady=12)
        outer.pack(fill="both", expand=True)

        tk.Label(
            outer,
            text="Справка по работе трекера взгляда",
            font=("Helvetica", 17, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        tk.Frame(outer, height=1, bg="#cccccc").pack(fill="x", pady=(0, 8))

        text_frame = tk.Frame(outer, relief="flat", bd=0)
        text_frame.pack(fill="both", expand=True)

        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side="right", fill="y")

        bg = self._window.cget("bg")
        text = tk.Text(
            text_frame,
            yscrollcommand=scrollbar.set,
            wrap="word",
            state="normal",
            padx=14,
            pady=10,
            font=("Helvetica", 13),
            cursor="arrow",
            relief="flat",
            bd=0,
            bg=bg,
            highlightthickness=0,
        )
        text.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=text.yview)

        # ── теги ──────────────────────────────────────────────────────────────
        text.tag_configure(
            "h1", font=("Helvetica", 14, "bold"),
            foreground="#1a1a2e", spacing1=16, spacing3=4,
        )
        text.tag_configure(
            "bold", font=("Helvetica", 13, "bold"),
        )
        text.tag_configure(
            "body", font=("Helvetica", 13), lmargin1=6, lmargin2=6,
        )
        text.tag_configure(
            "li", font=("Helvetica", 13), lmargin1=18, lmargin2=30,
        )
        text.tag_configure(
            "li2", font=("Helvetica", 13), lmargin1=36, lmargin2=48,
        )
        text.tag_configure(
            "key",
            font=("Courier", 13, "bold"),
            foreground="#0055bb",
            background="#dde8ff",
        )
        text.tag_configure(
            "warn", font=("Helvetica", 13, "bold"), foreground="#b03030",
        )
        text.tag_configure(
            "path", font=("Courier", 12), foreground="#555555",
        )

        def w(*pairs: tuple[str, str | list]) -> None:
            """Вставляет текст с тегами: w(("текст", "тег"), ...)"""
            for content, tags in pairs:
                if isinstance(tags, str):
                    tags = (tags,)
                text.insert("end", content, tags)

        def nl(n: int = 1) -> None:
            text.insert("end", "\n" * n)

        # ── РЕЖИМЫ РАБОТЫ ────────────────────────────────────────────────────
        w(("Режимы работы приложения\n", "h1"))
        w(("Главное меню предлагает три сценария работы:\n", "body"))
        nl()
        w(("  •  ", "li"), ("Испытать трекер", "bold"), ("  —  запуск без изображения. "
            "Используется для проверки и настройки отслеживания. "
            "Данные взгляда не сохраняются (если не запустить тест).\n", "li"))
        w(("  •  ", "li"), ("Применить трекер", "bold"), ("  —  выберите изображение, "
            "затем настройте трекер и запустите. После сессии строятся диаграмма "
            "рассеивания и тепловая карта; все файлы сохраняются в папку испытания.\n", "li"))
        w(("  •  ", "li"), ("Графики", "bold"), ("  —  построить графики по уже "
            "записанным данным из выбранной папки испытания без повторного запуска.\n", "li"))
        nl(2)

        # ── КОНФИГУРАЦИЯ ──────────────────────────────────────────────────────
        w(("Параметры конфигурации\n", "h1"))
        params = [
            ("Порт камеры",
             "индекс устройства: 0 — основная веб-камера, 1–2 — дополнительные."),
            ("Разрешение окна",
             "размер окна трекера (не больше разрешения монитора). "
             "В режиме «Применить трекер» предлагаются варианты 90 %, 80 % и 50 % от экрана."),
            ("Фиксации взгляда",
             "включает детектор фиксаций — устойчивых остановок взгляда "
             "(обозначаются кружком на диаграммах)."),
            ("Моргания",
             "включает счётчик морганий; результат отображается в левом верхнем "
             "углу окна трекера."),
            ("MA сглаживание",
             "скользящее среднее для координат взгляда — уменьшает дрожание. "
             "Настраивается порог сброса и ширина окна."),
            ("EXP сглаживание",
             "экспоненциальное сглаживание движения зоны взгляда. "
             "Коэффициент α ближе к 1 — быстрее реакция, ближе к 0 — плавнее."),
        ]
        for name, desc in params:
            w(("  •  ", "li"), (name, "bold"), (f"  —  {desc}\n", "li"))
        nl(2)

        # ── КАЛИБРОВКА ────────────────────────────────────────────────────────
        w(("Калибровка\n", "h1"))
        w(("Перед работой трекер выполняет трёхточечную калибровку по зрачкам. "
           "На экране последовательно появляются красные точки — посмотрите на каждую "
           "и нажмите ", "body"),
          ("ПРОБЕЛ", "key"),
          (" для фиксации:\n", "body"))
        nl()
        for step in [
            "1.  По центру экрана",
            "2.  В левом верхнем углу окна",
            "3.  В правом нижнем углу окна",
        ]:
            w((f"       {step}\n", "li2"))
        nl()
        w(("  ⚠  ", "warn"),
          ("Не двигайте головой и не меняйте расстояние до экрана во время работы "
           "трекера — положение должно оставаться таким же, как при калибровке.\n", "body"))
        w(("  Если трекер потерял точность — нажмите ", "body"),
          ("K", "key"),
          (" для повторной калибровки.\n", "body"))
        nl(2)

        # ── КЛАВИШИ ───────────────────────────────────────────────────────────
        w(("Управление клавиатурой\n", "h1"))
        w(("Перед использованием горячих клавиш переключитесь на ", "body"),
          ("английскую раскладку", "bold"),
          (".\n\n", "body"))

        keybinds = [
            ("ПРОБЕЛ", "зафиксировать точку взгляда при калибровке"),
            ("Q",      "завершить работу трекера"),
            ("K",      "перезапустить калибровку"),
            ("T",      "тест по квадрату — 4 цели по углам (25 % и 75 % экрана)"),
            ("I",      "тест по кресту — 8 целей с возвратом к центру"),
            ("U",      "тест с динамической (движущейся) целью"),
        ]
        for key, desc in keybinds:
            text.insert("end", "    ")
            w((f" {key} ", "key"), (f"   {desc}\n", "li"))
        nl(2)

        # ── ТЕСТЫ ─────────────────────────────────────────────────────────────
        w(("Тесты точности\n", "h1"))
        w(("Тесты доступны только после завершения калибровки. "
           "По окончании теста данные сохраняются и автоматически строится диаграмма "
           "рассеивания с метриками для каждой цели:\n\n", "body"))
        metrics = [
            ("Accuracy",   "% попаданий зоны взгляда в круг цели"),
            ("Hits",       "число точек, попавших в зону цели"),
            ("RMS Error",  "среднеквадратичная ошибка отклонения"),
            ("Av. dist",   "средняя дистанция от центра взгляда до цели"),
        ]
        for m, desc in metrics:
            w(("  •  ", "li"), (m, "bold"), (f"  —  {desc}\n", "li"))
        nl(2)

        # ── ФАЙЛЫ ─────────────────────────────────────────────────────────────
        w(("Файлы результатов испытания\n", "h1"))
        w(("Каждое испытание сохраняется в отдельную папку:\n", "body"))
        w(("  ", "li"), ("tests/gazeTracktionN/\n", "path"))
        nl()
        files = [
            ("gazeN.txt",            "координаты взгляда, радиус зоны и метки времени"),
            ("fixN.txt",             "данные фиксаций (при включённом детекторе)"),
            ("image.jpg",            "исходное изображение испытания"),
            ("scatter_plotN.jpg",    "диаграмма рассеивания взгляда"),
            ("heatmapN.jpg",         "тепловая карта взгляда"),
        ]
        for fname, desc in files:
            w(("  •  ", "li"), (fname, "path"), (f"  —  {desc}\n", "li"))

        text.configure(state="disabled")

        tk.Frame(outer, height=1, bg="#cccccc").pack(fill="x", pady=(10, 0))
        tk.Button(
            outer,
            text="Закрыть",
            command=self._window.destroy,
            width=14,
        ).pack(pady=(8, 0))

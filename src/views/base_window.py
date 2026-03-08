"""
Базовый класс для всех окон GUI.
Содержит общие методы: центрирование, создание разделителей, стили.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class BaseWindow:

    @staticmethod
    def center_window(window: tk.Tk | tk.Toplevel, width: int, height: int, y_offset: int = 0) -> None:
        sw = window.winfo_screenwidth()
        sh = window.winfo_screenheight()
        x = (sw // 2) - (width // 2)
        y = (sh // 2) - (height // 2) + y_offset
        window.geometry(f"{width}x{height}+{x}+{y}")

    @staticmethod
    def create_separator(parent: tk.Widget) -> tk.Canvas:
        line = tk.Canvas(parent, height=2, bd=0, highlightthickness=0, relief="flat")
        line.pack(fill="x", padx=2)
        line.create_line(0, 1, 10000, 1, fill="black")
        return line

    @staticmethod
    def create_labeled_combobox(
        parent: tk.Widget,
        label_text: str,
        values: list,
        default,
        readonly: bool = True,
        padx: int = 0,
        state: str | None = None,
    ) -> tuple[tk.Label, ttk.Combobox]:
        label = tk.Label(parent, text=label_text)
        label.pack(anchor="w", pady=2, padx=padx)

        cb_state = "readonly" if readonly else "normal"
        if state:
            cb_state = state
        combo = ttk.Combobox(parent, values=values, state=cb_state)
        combo.pack(pady=2, padx=padx, fill="x")
        if values:
            idx = values.index(default) if default in values else 0
            combo.set(values[idx])
        return label, combo

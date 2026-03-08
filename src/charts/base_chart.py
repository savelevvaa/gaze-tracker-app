"""
Базовый класс для графиков: общая логика загрузки данных, отрисовки фиксаций, сохранения.
Устраняет дублирование кода визуализации фиксаций между scatter_plot_pictures,
scatter_plot_testing и scatter_plot_testingM.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.colors import LinearSegmentedColormap

from src.config import (
    SCATTER_MAX_POINT_AREA,
    FIXATION_MAX_AREA,
    FIXATION_CMAP_COLORS,
    CHART_DPI,
    CHART_JPEG_QUALITY,
)
from src.utils.logger import log


def get_folder_number(path: str) -> int | None:
    match = re.search(r"gazeTracktion(\d+)", path)
    return int(match.group(1)) if match else None


def load_gaze_data_picture(filepath: str) -> pd.DataFrame:
    """Загружает gaze-файл формата: x,y,r,timestamp,time."""
    rows = []
    with open(filepath, "r") as f:
        for line in f:
            parts = line.strip().split(",")
            if len(parts) == 5:
                x, y, r, ts, t = parts
                s = min(np.pi * (int(r) ** 2), SCATTER_MAX_POINT_AREA)
                rows.append((int(x), int(y), int(r), int(s), int(ts), t))
    return pd.DataFrame(rows, columns=["x", "y", "r", "s", "timestamp", "time"])


def load_gaze_data_testing(filepath: str) -> tuple[pd.DataFrame, int]:
    """Загружает gaze-файл тестирования. Возвращает (df, row_len)."""
    rows = []
    row_len = 0
    with open(filepath, "r") as f:
        first = f.readline().strip().split(",")
        row_len = len(first)
        f.seek(0)

        if row_len == 6:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) == 6:
                    x, y, tx, ty, ts, t = parts
                    rows.append((int(x), int(y), int(tx), int(ty), int(ts), t))
            df = pd.DataFrame(rows, columns=["x", "y", "target_x", "target_y", "timestamp", "time"])
        else:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) == 7:
                    x, y, r, tx, ty, ts, t = parts
                    s = min(np.pi * (int(r) ** 2), SCATTER_MAX_POINT_AREA)
                    rows.append((int(x), int(y), int(r), int(s), int(tx), int(ty), int(ts), t))
            df = pd.DataFrame(
                rows, columns=["x", "y", "r", "s", "target_x", "target_y", "timestamp", "time"]
            )
    return df, row_len


def load_gaze_data_moving(filepath: str) -> pd.DataFrame:
    """Загружает gaze-файл движущегося тестирования: x,y,r,tx,ty,ts,time."""
    rows = []
    with open(filepath, "r") as f:
        for line in f:
            parts = line.strip().split(",")
            if len(parts) == 7:
                x, y, r, tx, ty, ts, t = parts
                s = min(np.pi * (int(r) ** 2), 2000)
                rows.append((int(x), int(y), int(r), int(s), int(tx), int(ty), int(ts), t))
    return pd.DataFrame(rows, columns=["x", "y", "r", "s", "target_x", "target_y", "timestamp", "time"])


def load_fixation_data(filepath: str) -> pd.DataFrame:
    rows = []
    with open(filepath, "r") as f:
        for line in f:
            parts = line.strip().split(",")
            if len(parts) == 6:
                fx, fy, fr, dur, disp, std = parts
                s = min(np.pi * ((int(fr) / 3) ** 2), FIXATION_MAX_AREA)
                rows.append(
                    (int(fx), int(fy), float(fr), int(s), float(dur), float(disp), float(std))
                )
    return pd.DataFrame(
        rows, columns=["fix_x", "fix_y", "fix_radius", "s", "duration", "dispersion", "std_dev"]
    )


def draw_fixations(
    ax: plt.Axes,
    df_fix: pd.DataFrame,
    width: int,
    height: int,
    show_numbers: bool = False,
) -> None:
    """Рисует фиксации с градиентной colormap и легендой. Общий код для всех графиков."""
    if df_fix.empty:
        return

    min_dur = df_fix["duration"].min()
    max_dur = df_fix["duration"].max()
    drange = max_dur - min_dur
    if drange < 1e-9:
        norm_dur = pd.Series([0.5] * len(df_fix))
    else:
        norm_dur = (df_fix["duration"] - min_dur) / drange

    cmap = LinearSegmentedColormap.from_list("custom_cmap", FIXATION_CMAP_COLORS)
    colors = cmap(norm_dur)

    for idx, (fx, fy, fr, color) in enumerate(
        zip(df_fix["fix_x"], df_fix["fix_y"], df_fix["fix_radius"], colors), start=1
    ):
        circle = Circle(
            (fx, fy), fr, color=color, fill=False, hatch="//", linewidth=1, alpha=0.3
        )
        ax.add_patch(circle)
        if show_numbers:
            plt.text(fx, fy, str(idx), fontsize=8, color="black", ha="center", va="center")

    gradient = np.linspace(0, 1, 256).reshape(1, -1)
    gradient = np.vstack([gradient] * 5)
    ax.imshow(
        gradient,
        aspect="equal",
        cmap=cmap,
        extent=[0.02 * width, 0.12 * width, 0.92 * height, 0.95 * height],
    )

    plt.text(
        0.025 * width,
        0.973 * height,
        f"{min_dur:.2f} с",
        fontsize=6,
        color="black",
        bbox=dict(facecolor="white", alpha=0.7),
    )
    plt.text(
        0.115 * width,
        0.973 * height,
        f"{max_dur:.2f} с",
        fontsize=6,
        color="black",
        ha="right",
        bbox=dict(facecolor="white", alpha=0.7),
    )


def save_and_show(savename: str) -> None:
    jpeg_name = re.sub(r"\.png$", ".jpg", savename)
    plt.savefig(
        jpeg_name,
        dpi=CHART_DPI,
        format="jpeg",
        pil_kwargs={"quality": CHART_JPEG_QUALITY, "optimize": True},
    )
    log(f"График сохранён: {jpeg_name}", "SUCCESS", "charts")
    plt.show()

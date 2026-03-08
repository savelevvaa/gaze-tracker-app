"""
Гистограмма распределения радиусов зоны взгляда.
Воспроизводит логику оригинального charts.py:radius_hist().
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from src.config import CHART_HIST_FIGSIZE
from src.charts.base_chart import get_folder_number, save_and_show


class HistogramChart:

    @staticmethod
    def plot(
        folder_path: str,
        title: str = "",
        xlable: str = "",
        ylable: str = "",
    ) -> None:
        num = get_folder_number(folder_path)
        gaze_path = f"{folder_path}/gaze{num}.txt"

        radii = []
        with open(gaze_path, "r") as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) >= 3:
                    radii.append(int(parts[2]))

        df = pd.DataFrame(radii, columns=["r"])

        plt.figure(figsize=CHART_HIST_FIGSIZE)
        plt.hist(df["r"].values, bins=30, color="blue", alpha=0.7, edgecolor="black", density=True)
        plt.title(title)
        plt.xlabel(xlable)
        plt.ylabel(ylable)
        plt.grid(axis="y", linestyle="--", alpha=0.7)

        save_and_show(f"{folder_path}/radius_hist{num}.png")

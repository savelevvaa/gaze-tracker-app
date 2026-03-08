"""
Тепловая карта: gaussian KDE + custom colormap.
Воспроизводит логику оригинального charts.py:heatmap_pictures().
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
import cv2
from matplotlib.colors import LinearSegmentedColormap
from scipy.stats import gaussian_kde
from scipy.ndimage import gaussian_filter

from src.config import (
    CHART_FIGSIZE,
    HEATMAP_BW_METHOD,
    HEATMAP_SIGMA,
    HEATMAP_CUSTOM_COLORS,
    TARGET_RADIUS_SCALE,
)
from src.charts.base_chart import get_folder_number, save_and_show
from src.utils.logger import log


class HeatmapChart:

    @staticmethod
    def plot(
        folder_path: str,
        width: int = 1920,
        height: int = 1080,
        title: str = "",
        xlable: str = "",
        ylable: str = "",
    ) -> None:
        num = get_folder_number(folder_path)
        gaze_path = f"{folder_path}/gaze{num}.txt"

        raw = []
        row_len = 0
        with open(gaze_path, "r") as f:
            first = f.readline().strip().split(",")
            row_len = len(first)
            f.seek(0)

            if row_len == 7:
                for line in f:
                    parts = line.strip().split(",")
                    if len(parts) == 7:
                        raw.append((int(parts[0]), int(parts[1]), int(parts[4]), int(parts[5])))
            else:
                for line in f:
                    parts = line.strip().split(",")
                    if len(parts) >= 2:
                        raw.append((int(parts[0]), int(parts[1])))

        if not raw:
            log("Нет данных для тепловой карты", "WARNING", "charts")
            return

        if row_len == 7:
            x_vals = [r[0] for r in raw]
            y_vals = [r[1] for r in raw]
            tx_vals = [r[2] for r in raw]
            ty_vals = [r[3] for r in raw]
        else:
            x_vals = [r[0] for r in raw]
            y_vals = [r[1] for r in raw]

        xy = np.vstack([x_vals, y_vals])
        kde = gaussian_kde(xy, bw_method=HEATMAP_BW_METHOD)

        xi, yi = np.linspace(0, width, 100), np.linspace(0, height, 100)
        xi, yi = np.meshgrid(xi, yi)
        zi = kde(np.vstack([xi.flatten(), yi.flatten()])).reshape(xi.shape)
        zi = gaussian_filter(zi, sigma=HEATMAP_SIGMA)

        cmap = LinearSegmentedColormap.from_list("custom_cmap", HEATMAP_CUSTOM_COLORS, N=256)

        if row_len == 7:
            unique_targets = list(set(zip(tx_vals, ty_vals)))
            bg = np.ones((height, width, 3))
            plt.figure(figsize=CHART_FIGSIZE)
            plt.imshow(bg)

            aim_radius = int(width * TARGET_RADIUS_SCALE)
            for tgt in unique_targets:
                c = plt.Circle(tgt, aim_radius, color="blue", fill=False, linewidth=2)
                plt.gca().add_patch(c)
        else:
            bg_path = f"{folder_path}/image.jpg"
            bg = cv2.imread(bg_path)
            if bg is not None:
                bg = cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)
                bg = cv2.resize(bg, (width, height))
            else:
                bg = np.ones((height, width, 3))

            plt.figure(figsize=CHART_FIGSIZE)
            plt.imshow(bg)

        plt.imshow(
            zi,
            extent=[0, width, 0, height],
            origin="lower",
            cmap=cmap,
            interpolation="bilinear",
            alpha=0.9,
        )

        plt.title(title)
        plt.xlabel(xlable)
        plt.ylabel(ylable)
        plt.xlim(0, width)
        plt.ylim(height, 0)
        save_and_show(f"{folder_path}/heatmap{num}.png")

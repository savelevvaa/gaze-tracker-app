"""
Диаграммы рассеивания: по изображению, по статическому тестированию, по динамическому.
Воспроизводит логику оригинальных scatter_plot_pictures, scatter_plot_testing, scatter_plot_testingM.
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
import cv2

from src.config import CHART_FIGSIZE, TARGET_RADIUS_SCALE
from src.utils.logger import log
from src.charts.base_chart import (
    get_folder_number,
    load_gaze_data_picture,
    load_gaze_data_testing,
    load_gaze_data_moving,
    load_fixation_data,
    draw_fixations,
    save_and_show,
)


class ScatterPlotChart:

    @staticmethod
    def plot_pictures(
        folder_path: str,
        width: int = 1920,
        height: int = 1080,
        fixations: bool = False,
        alpha_bg: float = 0.2,
        alpha_gaze: float = 0.05,
        title: str = "",
        xlable: str = "",
        ylable: str = "",
    ) -> None:
        num = get_folder_number(folder_path)
        gaze_path = f"{folder_path}/gaze{num}.txt"
        fix_path = f"{folder_path}/fix{num}.txt"

        df = load_gaze_data_picture(gaze_path)
        x, y, s = df["x"].tolist(), df["y"].tolist(), df["s"].tolist()

        bg = cv2.imread(f"{folder_path}/image.jpg")
        bg = cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)
        bg = cv2.resize(bg, (width, height))

        plt.figure(figsize=CHART_FIGSIZE)
        plt.imshow(bg, alpha=alpha_bg)
        plt.scatter(x, y, color="red", s=s, alpha=alpha_gaze)

        if fixations:
            try:
                df_fix = load_fixation_data(fix_path)
                ax = plt.gca()
                draw_fixations(ax, df_fix, width, height, show_numbers=True)
            except Exception as e:
                log(f"Ошибка при обработке фиксаций: {e}", "ERROR", "charts")

        plt.title(title)
        plt.xlabel(xlable)
        plt.ylabel(ylable)
        plt.xlim(0, width)
        plt.ylim(height, 0)
        save_and_show(f"{folder_path}/scatter_plot{num}.png")

    @staticmethod
    def plot_testing(
        folder_path: str,
        width: int = 1920,
        height: int = 1080,
        fixations: bool = False,
    ) -> None:
        num = get_folder_number(folder_path)
        gaze_path = f"{folder_path}/gaze{num}.txt"
        fix_path = f"{folder_path}/fix{num}.txt"

        df, row_len = load_gaze_data_testing(gaze_path)
        x = df["x"].tolist()
        y = df["y"].tolist()
        target_x = df["target_x"].tolist()
        target_y = df["target_y"].tolist()

        has_radius = "r" in df.columns
        if has_radius:
            r_vals = df["r"].tolist()
            s_vals = df["s"].tolist()

        unique_targets = list(set(zip(target_x, target_y)))
        target_radius = int(width * TARGET_RADIUS_SCALE)

        img_array = np.ones((height, width, 3))
        plt.figure(figsize=CHART_FIGSIZE)
        plt.imshow(img_array)

        target_metrics = {}
        for target in unique_targets:
            tx_pos, ty_pos = target
            hits = 0
            valid_pts = 0
            sq_errors = []
            distances = []

            tgt_data = df[(df["target_x"] == tx_pos) & (df["target_y"] == ty_pos)]

            for _, row in tgt_data.iterrows():
                xp, yp = row["x"], row["y"]
                rr = row["r"] if has_radius else 50
                d = max(0, np.sqrt((xp - tx_pos)**2 + (yp - ty_pos)**2) - (rr + target_radius))
                if d <= target_radius * 2:
                    valid_pts += 1
                    distances.append(d)
                    if d == 0:
                        hits += 1
                    sq_errors.append(d**2)

            total = valid_pts
            acc = hits / total * 100 if total > 0 else 0
            rms = np.sqrt(np.mean(sq_errors)) if sq_errors else 0
            mean_d = np.mean(distances) if distances else 0

            target_metrics[target] = {
                "accuracy": acc,
                "total_points": total,
                "hits": hits,
                "rms_error": rms,
                "mean_distance": mean_d,
            }

            circle = plt.Circle((tx_pos, ty_pos), target_radius, color="blue", fill=False, linewidth=2)
            plt.gca().add_patch(circle)

            plt.text(tx_pos + target_radius + 30, ty_pos - 85, f"Accuracy: {acc:.2f}%", fontsize=8, color="black", bbox=dict(facecolor="white", alpha=0.6))
            plt.text(tx_pos + target_radius + 30, ty_pos - 30, f"Hits: {hits}/{total}", fontsize=8, color="black", bbox=dict(facecolor="white", alpha=0.6))
            plt.text(tx_pos + target_radius + 30, ty_pos + 30, f"RMS: {rms:.2f}", fontsize=8, color="black", bbox=dict(facecolor="white", alpha=0.6))
            plt.text(tx_pos + target_radius + 30, ty_pos + 85, f"Av. dist: {round(mean_d, 2)}", fontsize=8, color="black", bbox=dict(facecolor="white", alpha=0.6))

        # Общие метрики
        total_all = sum(m["total_points"] for m in target_metrics.values())
        hits_all = sum(m["hits"] for m in target_metrics.values())
        mean_d_all = np.mean([m["mean_distance"] for m in target_metrics.values()])
        acc_all = sum(m["accuracy"] * m["total_points"] for m in target_metrics.values()) / total_all if total_all > 0 else 0
        rms_all = np.sqrt(sum(m["rms_error"]**2 * m["total_points"] for m in target_metrics.values()) / total_all) if total_all > 0 else 0

        plt.text(0.02*width, 0.05*height, f"Average distance to aim: {mean_d_all:.2f}", fontsize=12, color="black", bbox=dict(facecolor="white", alpha=0.7))
        plt.text(0.02*width, 0.10*height, f"Total hits: {total_all}", fontsize=12, color="black", bbox=dict(facecolor="white", alpha=0.7))
        plt.text(0.02*width, 0.15*height, f"Hits: {hits_all}", fontsize=12, color="black", bbox=dict(facecolor="white", alpha=0.7))
        plt.text(0.02*width, 0.20*height, f"Accuracy: {acc_all:.2f}%", fontsize=12, color="black", bbox=dict(facecolor="white", alpha=0.7))
        plt.text(0.02*width, 0.25*height, f"RMS: {rms_all:.2f}", fontsize=12, color="black", bbox=dict(facecolor="white", alpha=0.7))

        if has_radius:
            plt.scatter(x, y, color="red", s=s_vals, alpha=0.05)
        else:
            plt.scatter(x, y, color="red", s=1000, alpha=0.05)

        if fixations:
            try:
                df_fix = load_fixation_data(fix_path)
                ax = plt.gca()
                draw_fixations(ax, df_fix, width, height)
                plt.scatter(df_fix["fix_x"], df_fix["fix_y"], color=plt.cm.Blues(0.5), s=df_fix["s"], alpha=0.2)
            except Exception as e:
                log(f"Ошибка при обработке фиксаций: {e}", "ERROR", "charts")

        plt.title("Визуализация взгляда пользователя (Тестирование)")
        plt.xlabel("Х координаты по ширине")
        plt.ylabel("Y координаты по высоте")
        plt.xlim(0, width)
        plt.ylim(height, 0)
        save_and_show(f"{folder_path}/scatter_plot_testing{num}.png")

    @staticmethod
    def plot_testing_moving(
        folder_path: str,
        width: int = 1920,
        height: int = 1080,
        fixations: bool = False,
        heatmap: bool = False,
    ) -> None:
        from src.charts.heatmap import HeatmapChart

        num = get_folder_number(folder_path)
        gaze_path = f"{folder_path}/gaze{num}.txt"
        fix_path = f"{folder_path}/fix{num}.txt"

        df = load_gaze_data_moving(gaze_path)

        if heatmap:
            from scipy.stats import gaussian_kde
            from scipy.ndimage import gaussian_filter
            from src.config import HEATMAP_BW_METHOD, HEATMAP_SIGMA

            xh = df["x"].tolist()
            yh = df["y"].tolist()
            xy = np.vstack([xh, yh])
            kde = gaussian_kde(xy, bw_method=HEATMAP_BW_METHOD)
            xi, yi = np.linspace(0, width, 100), np.linspace(0, height, 100)
            xi, yi = np.meshgrid(xi, yi)
            zi = kde(np.vstack([xi.flatten(), yi.flatten()])).reshape(xi.shape)
            zi = gaussian_filter(zi, sigma=HEATMAP_SIGMA)

            plt.figure(figsize=CHART_FIGSIZE)
            plt.imshow(zi, extent=[0, width, 0, height], origin="lower", cmap="jet", interpolation="bilinear", alpha=0.8)
            plt.title("Тепловая карта взгляда пользователя на динамический объект)")
            plt.xlabel("Х координаты по ширине")
            plt.ylabel("Y координаты по высоте")
            plt.xlim(0, width)
            plt.ylim(height, 0)
            save_and_show(f"{folder_path}/scatter_plot_testingMheatmap{num}.png")

        x = df["x"].tolist()
        y = df["y"].tolist()
        r = df["r"].tolist()
        s = df["s"].tolist()
        tx = df["target_x"].tolist()
        ty = df["target_y"].tolist()

        img_array = np.ones((height, width, 3))
        plt.figure(figsize=CHART_FIGSIZE)
        plt.imshow(img_array)

        target_radius = 100
        start_c = plt.Circle((tx[0], ty[0]), target_radius, color="green", fill=False, linewidth=2)
        end_c = plt.Circle((tx[-1], ty[-1]), target_radius, color="green", fill=False, linewidth=2)
        plt.gca().add_patch(start_c)
        plt.gca().add_patch(end_c)

        plt.scatter(x, y, color="red", s=s, alpha=0.05)

        if fixations:
            try:
                df_fix = load_fixation_data(fix_path)
                ax = plt.gca()
                draw_fixations(ax, df_fix, width, height)
                plt.scatter(df_fix["fix_x"], df_fix["fix_y"], color=plt.cm.Blues(0.5), s=df_fix["s"], alpha=0.2)
            except Exception as e:
                log(f"Ошибка при обработке фиксаций: {e}", "ERROR", "charts")

        # Метрики
        distances = []
        hits = 0
        total = len(x)
        valid_pts = 0
        missed_x, missed_y = [], []

        for i in range(total):
            d = max(0, np.sqrt((x[i] - tx[i])**2 + (y[i] - ty[i])**2) - (r[i] + target_radius))
            if d <= target_radius * 2:
                valid_pts += 1
                distances.append(d)
            if d == 0:
                hits += 1
            else:
                missed_x.append(tx[i])
                missed_y.append(ty[i])

        accuracy = (hits / valid_pts) * 100 if valid_pts > 0 else 0
        mean_d = np.mean(distances) if distances else 0
        rms = np.sqrt(np.mean(np.array(distances)**2)) if distances else 0

        plt.text(0.02*width, 0.05*height, f"Средняя дистанция до цели: {mean_d:.2f} пикселей", fontsize=12, color="black", bbox=dict(facecolor="white", alpha=0.7))
        plt.text(0.02*width, 0.10*height, f"Точность: {accuracy:.2f}% ({hits}/{valid_pts})", fontsize=12, color="black", bbox=dict(facecolor="white", alpha=0.7))
        plt.text(0.02*width, 0.15*height, f"RMS ошибка: {rms:.2f}", fontsize=12, color="black", bbox=dict(facecolor="white", alpha=0.7))

        plt.scatter(missed_x, missed_y, color="black", s=2, label="Missed Targets")

        plt.title("Визуализация данных взгляда пользователя по динамическому ОУ")
        plt.xlabel("Х координаты по ширине")
        plt.ylabel("Y координаты по высоте")
        plt.xlim(0, width)
        plt.ylim(height, 0)
        save_and_show(f"{folder_path}/scatter_plot_testingM{num}.png")

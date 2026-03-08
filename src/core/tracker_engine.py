"""
TrackerEngine — главный покадровый цикл трекера.
Объединяет камеру, FaceMesh, калибровку, расчёт взгляда, фиксации, моргания
и режимы тестирования в единый управляемый процесс.

Запускается в отдельном потоке; GUI остаётся отзывчивым.
"""

from __future__ import annotations

import time
import threading
from dataclasses import dataclass
from datetime import datetime

import cv2
import numpy as np

from src.config import (
    LEFT_EYE_INDICES,
    RIGHT_EYE_INDICES,
    LEFT_PUPIL_IDX,
    RIGHT_PUPIL_IDX,
    NOSE_IDX,
    GAZE_AREA_COLOR_NORMAL,
    GAZE_AREA_COLOR_FIXATION,
    GAZE_AREA_BORDER_NORMAL,
    GAZE_AREA_BORDER_FIXATION,
    OFFSCREEN_MAX_DISTANCE,
    OFFSCREEN_MIN_RADIUS,
    OFFSCREEN_MAX_RADIUS,
    COUNTDOWN_STEPS,
    COUNTDOWN_DELAY_MS,
    MAX_CONSECUTIVE_READ_FAILURES,
)
from src.core.camera import CameraManager
from src.core.face_detector import FaceDetector
from src.core.calibration import Calibrator
from src.core.gaze_calculator import GazeCalculator
from src.core.blink_detector import BlinkDetector
from src.core.fixation_detector import FixationDetector
from src.core.testing.base_test import BaseTest
from src.core.testing.square_test import SquareTest
from src.core.testing.cross_test import CrossTest
from src.core.testing.moving_test import MovingTest
from src.models.state import TrackerState, CalibrationStage
from src.models.gaze_data import GazeRecord
from src.models.session import Session
from src.utils.logger import log


@dataclass
class TrackerConfig:
    camera_port: int
    resolution: str
    cam_resolution: str | None
    use_dshow: bool
    fixation_enabled: bool
    blink_enabled: bool
    picture_test: bool
    folder_path: str
    file_path: str | None
    duration: int
    ma_threshold: float
    ma_width: int
    exp_alpha: float


@dataclass
class SessionResult:
    folder_name: str
    width: int
    height: int
    tested: bool
    tested_moving: bool


class TrackerEngine:
    """
    Главный движок трекера. Метод start() содержит бесконечный цикл обработки кадров.
    Предназначен для запуска в отдельном потоке.
    """

    def __init__(self, config: TrackerConfig) -> None:
        self._config = config
        self._stop_event = threading.Event()

        # Парсинг разрешения
        self._screen_w, self._screen_h = map(int, config.resolution.split("x"))

        # Подмодули
        self._camera = CameraManager()
        self._face_detector = FaceDetector()
        self._calibrator = Calibrator(self._screen_w, self._screen_h)
        self._gaze_calc = GazeCalculator(
            self._screen_w,
            self._screen_h,
            config.ma_threshold,
            config.ma_width,
            config.exp_alpha,
        )
        self._blink_detector = BlinkDetector() if config.blink_enabled else None
        self._fixation_detector = FixationDetector() if config.fixation_enabled else None

        # Состояние
        self._state = TrackerState.INITIALIZING
        self._session: Session | None = None
        self._active_test: BaseTest | None = None
        self._test_start_time: float = 0.0

        # Результат
        self._tested = False
        self._tested_moving = False

        # Картинка
        self._pic_frame: np.ndarray | None = None
        self._pic_frame_orig: np.ndarray | None = None
        self._img_read = False

        # Для маппинга landmarks на canvas
        self._cam_frame_w = 0
        self._cam_frame_h = 0
        self._cam_offset_x = 0
        self._cam_offset_y = 0

    def request_stop(self) -> None:
        """Потокобезопасный запрос на остановку трекера."""
        self._stop_event.set()

    def get_result(self) -> SessionResult:
        folder = self._session.folder_name if self._session else ""
        return SessionResult(
            folder_name=folder,
            width=self._screen_w,
            height=self._screen_h,
            tested=self._tested,
            tested_moving=self._tested_moving,
        )

    def start(self) -> None:
        """Главный цикл. Блокирует вызывающий поток до завершения."""
        log("Трекер запущен", "INFO", "engine")

        ok = self._camera.open(
            self._config.camera_port,
            self._config.use_dshow,
            self._config.cam_resolution,
            self._screen_w,
            self._screen_h,
        )
        if not ok:
            self._state = TrackerState.FINISHED
            return

        self._state = TrackerState.CALIBRATING
        read_failures = 0

        while not self._stop_event.is_set():
            success, raw_frame = self._camera.read_frame()
            if not success or raw_frame is None:
                read_failures += 1
                if read_failures > MAX_CONSECUTIVE_READ_FAILURES:
                    log("Слишком много неудачных чтений камеры", "ERROR", "engine")
                    break
                continue
            read_failures = 0

            frame, cam_resized = self._prepare_frame(raw_frame)

            # FaceMesh обрабатывает кадр камеры (не canvas)
            rgb = cv2.cvtColor(cam_resized, cv2.COLOR_BGR2RGB)
            landmarks = self._face_detector.detect(rgb)

            frame_h, frame_w = frame.shape[:2]

            if self._config.picture_test and self._img_read:
                self._pic_frame = self._pic_frame_orig.copy()

            if landmarks:
                left_eye_lm, right_eye_lm = self._draw_landmarks(landmarks, frame)
                left_eye_center = landmarks[LEFT_PUPIL_IDX]
                right_eye_center = landmarks[RIGHT_PUPIL_IDX]
                nose = landmarks[NOSE_IDX]

                if not self._calibrator.is_done:
                    self._calibrator.draw_ui(frame)
                else:
                    # Моргания
                    if self._blink_detector:
                        count = self._blink_detector.update(left_eye_lm, right_eye_lm)
                        cv2.putText(
                            frame,
                            f"Blinks: {count}",
                            (60, 80),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            1.2,
                            (0, 0, 255),
                            2,
                            cv2.LINE_AA,
                        )

                    # Точка калибровки носа
                    if self._calibrator.nose_calib_mean_x is not None:
                        cv2.circle(
                            frame,
                            (self._calibrator.nose_calib_mean_x, self._calibrator.nose_calib_mean_y),
                            2,
                            (0, 0, 255),
                            2,
                        )
                        if self._config.picture_test and self._pic_frame is not None:
                            cv2.circle(
                                self._pic_frame,
                                (self._calibrator.nose_calib_mean_x, self._calibrator.nose_calib_mean_y),
                                2,
                                (0, 0, 255),
                                2,
                            )

                    # Расчёт взгляда
                    gaze = self._gaze_calc.calculate(
                        left_eye_center,
                        right_eye_center,
                        self._calibrator.left_top_x,
                        self._calibrator.left_top_y,
                        self._calibrator.right_bottom_x,
                        self._calibrator.right_bottom_y,
                    )

                    # Определение цвета зоны взгляда
                    if self._fixation_detector and self._fixation_detector.is_fixating:
                        color = GAZE_AREA_COLOR_FIXATION
                        border = GAZE_AREA_BORDER_FIXATION
                    else:
                        color = GAZE_AREA_COLOR_NORMAL
                        border = GAZE_AREA_BORDER_NORMAL

                    cv2.circle(frame, (gaze.x, gaze.y), gaze.radius, color, border)
                    cv2.putText(
                        frame,
                        f"{gaze.x} {gaze.y}",
                        (60, 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 255, 255),
                        2,
                        cv2.LINE_4,
                    )

                    if self._config.picture_test and self._pic_frame is not None:
                        cv2.circle(self._pic_frame, (gaze.x, gaze.y), gaze.radius, color, border)
                        cv2.putText(
                            self._pic_frame,
                            f"{gaze.x} {gaze.y}",
                            (60, 30),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            1,
                            (0, 255, 255),
                            2,
                            cv2.LINE_4,
                        )

                    # Фиксации
                    if self._fixation_detector:
                        fix_record = self._fixation_detector.update(
                            gaze.x, gaze.y, self._screen_w, self._screen_h
                        )
                        if fix_record and self._session:
                            self._session.add_fixation_record(fix_record)

                    # Указатель за экраном
                    self._draw_gaze_direction(frame, gaze.x, gaze.y)

                    # Запись данных в буфер сессии
                    if gaze.is_on_screen and self._session:
                        target_x, target_y = None, None
                        if self._active_test:
                            tgt = self._active_test.get_current_target()
                            if tgt:
                                if self._state == TrackerState.TESTING_MOVING:
                                    target_x, target_y = int(tgt[0]), int(tgt[1])
                                else:
                                    target_x = int(tgt[0] * frame_w)
                                    target_y = int(tgt[1] * frame_h)

                        ts = int(time.time())
                        time_str = datetime.now().strftime("%M:%S.%f")[:-3]
                        self._session.add_gaze_record(
                            GazeRecord(
                                x=gaze.x,
                                y=gaze.y,
                                radius=gaze.radius,
                                timestamp=ts,
                                time_str=time_str,
                                target_x=target_x,
                                target_y=target_y,
                            )
                        )

            # Обработка клавиш
            key = cv2.waitKey(1) & 0xFF
            should_quit = self._handle_key(key, landmarks, frame_w, frame_h)

            # Тестирование
            if self._active_test:
                elapsed = time.time() - self._test_start_time
                finished = self._active_test.update(frame, elapsed)
                if finished:
                    self._finish_test()
                    should_quit = True

            # Показ изображения
            if (
                self._config.picture_test
                and self._calibrator.is_done
                and self._state not in (
                    TrackerState.TESTING_SQUARE,
                    TrackerState.TESTING_CROSS,
                    TrackerState.TESTING_MOVING,
                )
            ):
                should_quit = self._handle_picture_mode(frame) or should_quit

            if should_quit:
                break

            # Отображение
            if self._config.picture_test and self._pic_frame is not None and self._img_read:
                cv2.imshow("Eye tracker", self._pic_frame)
            else:
                cv2.imshow("Eye tracker", frame)

        # Завершение
        self._state = TrackerState.FINISHED
        if self._session:
            self._session.flush()
        self._camera.release()
        self._face_detector.close()
        log("Трекер завершил работу", "SUCCESS", "engine")

    # ------------------------------------------------------------------
    # Внутренние методы
    # ------------------------------------------------------------------

    def _prepare_frame(self, raw_frame: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Отражает, масштабирует и размещает кадр камеры на canvas нужного размера."""
        fh, fw = raw_frame.shape[:2]
        cam_aspect = fw / fh
        win_aspect = self._screen_w / self._screen_h

        raw_frame = cv2.flip(raw_frame, 1)

        if cam_aspect <= win_aspect:
            new_h = self._screen_h
            new_w = int(new_h * cam_aspect)
            resized = cv2.resize(raw_frame, (new_w, new_h))
            canvas = np.zeros((self._screen_h, self._screen_w, 3), dtype=np.uint8)
            x_off = (self._screen_w - new_w) // 2
            y_off = 0
            canvas[:, x_off : x_off + new_w] = resized
        else:
            new_w = self._screen_w
            new_h = int(new_w / cam_aspect)
            resized = cv2.resize(raw_frame, (new_w, new_h))
            canvas = np.zeros((self._screen_h, self._screen_w, 3), dtype=np.uint8)
            x_off = 0
            y_off = (self._screen_h - new_h) // 2
            canvas[y_off : y_off + new_h, :] = resized

        self._cam_frame_w = new_w
        self._cam_frame_h = new_h
        self._cam_offset_x = x_off
        self._cam_offset_y = y_off

        return canvas, resized

    def _draw_landmarks(self, landmarks, frame: np.ndarray):
        """Рисует точки глаз и носа на кадре. Возвращает координаты для EAR."""
        cw = self._cam_frame_w
        ch = self._cam_frame_h
        ox = self._cam_offset_x
        oy = self._cam_offset_y

        left_eye_lm = []
        right_eye_lm = []

        for idx in LEFT_EYE_INDICES:
            x = landmarks[idx].x * cw + ox
            y = landmarks[idx].y * ch + oy
            if idx == LEFT_PUPIL_IDX:
                cv2.circle(frame, (int(x), int(y)), 2, (0, 0, 255))
            else:
                left_eye_lm.append((x, y))
                cv2.circle(frame, (int(x), int(y)), 2, (0, 255, 0), -1)

        for idx in RIGHT_EYE_INDICES:
            x = landmarks[idx].x * cw + ox
            y = landmarks[idx].y * ch + oy
            if idx == RIGHT_PUPIL_IDX:
                cv2.circle(frame, (int(x), int(y)), 2, (0, 0, 255))
            else:
                right_eye_lm.append((x, y))
                cv2.circle(frame, (int(x), int(y)), 2, (0, 255, 0), -1)

        nose = landmarks[NOSE_IDX]
        cv2.circle(frame, (int(nose.x * cw + ox), int(nose.y * ch + oy)), 2, (0, 255, 255), 2)
        if self._config.picture_test and self._pic_frame is not None:
            cv2.circle(
                self._pic_frame,
                (int(nose.x * cw + ox), int(nose.y * ch + oy)),
                2,
                (0, 255, 255),
                2,
            )

        return left_eye_lm, right_eye_lm

    def _draw_gaze_direction(self, frame: np.ndarray, gaze_x: int, gaze_y: int) -> None:
        """Рисует индикатор направления взгляда за пределами экрана."""
        if 0 <= gaze_x <= self._screen_w and 0 <= gaze_y <= self._screen_h:
            return

        cx = self._screen_w // 2
        cy = self._screen_h // 2
        dx = gaze_x - cx
        dy = gaze_y - cy

        if dx != 0:
            slope = dy / dx
        else:
            slope = float("inf")

        if dx > 0:
            ix = self._screen_w
            iy = cy + slope * (self._screen_w - cx)
        else:
            ix = 0
            iy = cy + slope * (0 - cx)

        if not (0 <= iy <= self._screen_h):
            if dy > 0:
                iy = self._screen_h
                ix = cx + (self._screen_h - cy) / slope if slope != 0 else cx
            else:
                iy = 0
                ix = cx + (0 - cy) / slope if slope != 0 else cx

        dist_to_border = np.sqrt((gaze_x - ix) ** 2 + (gaze_y - iy) ** 2)
        r = OFFSCREEN_MAX_RADIUS - (OFFSCREEN_MAX_RADIUS - OFFSCREEN_MIN_RADIUS) * min(
            dist_to_border, OFFSCREEN_MAX_DISTANCE
        ) / OFFSCREEN_MAX_DISTANCE
        r = int(r)

        cv2.circle(frame, (int(ix), int(iy)), r, (0, 0, 255), -1)
        if self._config.picture_test and self._pic_frame is not None:
            cv2.circle(self._pic_frame, (int(ix), int(iy)), r, (0, 0, 255), -1)

    def _handle_key(self, key: int, landmarks, frame_w: int, frame_h: int) -> bool:
        """Обрабатывает нажатие клавиши. Возвращает True если нужно выходить."""
        if key == ord("q"):
            return True

        if key == ord(" ") and not self._calibrator.is_done and landmarks:
            left_eye = landmarks[LEFT_PUPIL_IDX]
            right_eye = landmarks[RIGHT_PUPIL_IDX]
            nose = landmarks[NOSE_IDX]
            self._calibrator.process_space_press(
                left_eye,
                right_eye,
                nose,
                self._cam_frame_w,
                self._cam_frame_h,
                self._cam_offset_x,
                self._cam_offset_y,
            )

        if key == ord("k") and self._active_test is None:
            self._calibrator.reset()
            self._gaze_calc.reset()
            if self._fixation_detector:
                self._fixation_detector.reset()
            self._state = TrackerState.CALIBRATING

        if self._calibrator.is_done and self._active_test is None:
            if key == ord("t"):
                self._start_test("Test_", SquareTest, TrackerState.TESTING_SQUARE)
            elif key == ord("i"):
                self._start_test("TestX_", CrossTest, TrackerState.TESTING_CROSS)
            elif key == ord("u"):
                self._start_test("TestM_", MovingTest, TrackerState.TESTING_MOVING)

        return False

    def _start_test(self, prefix: str, test_cls: type, state: TrackerState) -> None:
        self._session = Session(self._config.folder_path, prefix)
        self._active_test = test_cls(self._screen_w, self._screen_h)
        self._test_start_time = time.time()
        self._state = state
        log(f"Тестирование начато: {state.name}", "INFO", "engine")

    def _finish_test(self) -> None:
        if self._session:
            self._session.save_resolution(self._screen_w, self._screen_h)
            self._session.flush()

        if self._state == TrackerState.TESTING_MOVING:
            self._tested_moving = True
        else:
            self._tested = True

        log(f"Тестирование завершено: {self._state.name}", "SUCCESS", "engine")
        self._active_test = None

    def _handle_picture_mode(self, frame: np.ndarray) -> bool:
        """Управляет режимом испытания с изображением. Возвращает True при завершении."""
        if not self._img_read:
            self._countdown(frame)

            self._session = Session(self._config.folder_path, prefix="")

            image = cv2.imread(self._config.file_path)
            if image is None:
                log(f"Не удалось загрузить изображение: {self._config.file_path}", "ERROR", "engine")
                return True

            self._pic_frame_orig = cv2.resize(image, (self._screen_w, self._screen_h))
            self._pic_frame = self._pic_frame_orig.copy()
            cv2.imshow("Eye tracker", self._pic_frame)

            self._img_read = True
            self._test_start_time = time.time()
            self._state = TrackerState.PICTURE_TEST
            log("Испытание с изображением начато", "INFO", "engine")

        elapsed = time.time() - self._test_start_time
        if self._pic_frame is not None:
            cv2.putText(
                self._pic_frame,
                f"time left: {round(self._config.duration - elapsed, 2)}",
                (60, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 255),
                2,
                cv2.LINE_4,
            )

        if elapsed > self._config.duration:
            if self._session and self._pic_frame_orig is not None:
                self._session.save_image(self._pic_frame_orig)
                self._session.save_resolution(self._screen_w, self._screen_h)
                self._session.flush()
            log("Испытание с изображением завершено", "SUCCESS", "engine")
            return True

        return False

    def _countdown(self, frame: np.ndarray) -> None:
        """Обратный отсчёт 3-2-1 перед началом испытания."""
        for count in COUNTDOWN_STEPS:
            cd_frame = np.zeros((self._screen_h, self._screen_w, 3), dtype=np.uint8)
            if count > 0:
                cv2.putText(
                    cd_frame,
                    str(count),
                    (self._screen_w // 2 - 30, self._screen_h // 2),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    4,
                    (255, 255, 255),
                    5,
                    cv2.LINE_AA,
                )
            cv2.imshow("Eye tracker", cd_frame)
            cv2.waitKey(COUNTDOWN_DELAY_MS)

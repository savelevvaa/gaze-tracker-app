# Манифест новой архитектуры Gaze Tracker App v2.0

> Документ описывает полную архитектуру переписанного приложения для айтрекинга взгляда.
> Цель — сохранить 100% визуального и функционального поведения оригинала,
> устранив все 10 слабых сторон из PROFILING.md.

---

## 1. Цели рефакторинга

| # | Проблема из PROFILING.md | Решение в новой архитектуре |
|---|---|---|
| 1 | Блокировка GUI при работе трекера | Трекер запускается в отдельном `threading.Thread`; GUI остаётся отзывчивым |
| 2 | Массивное дублирование кода | Общие утилиты вынесены: логгер, файловый I/O, UI-хелперы, визуализация фиксаций |
| 3 | Хаотичное управление состоянием | Конечный автомат на `enum.Enum` с явными переходами между состояниями |
| 4 | Файловый I/O на каждом кадре | Буферизация данных в памяти (списки); запись одним блоком при завершении сессии |
| 5 | Отсутствие обработки ошибок | `try/except` с `messagebox.showerror`; валидация камеры, файлов, ввода |
| 6 | God Object (монолит GUI) | Каждое окно — отдельный класс; общий базовый класс `BaseWindow` |
| 7 | Магические числа | Все константы вынесены в `config.py` с именованными переменными |
| 8 | Примитивная калибровка | Та же 3-точечная логика (совместимость), но структурирована в отдельный модуль с возможностью расширения |
| 9 | Нет тестов, хрупкий формат данных | CSV с заголовками через `csv.writer`; dataclass-модели для данных |
| 10 | Нет конфига, платформо-зависимость | `config.py` с константами + `platform_utils.py` для кросс-платформенности |

---

## 2. Технологический стек (без изменений)

| Назначение | Библиотека |
|---|---|
| GUI | tkinter (stdlib) |
| Изображения в GUI | Pillow |
| Компьютерное зрение | OpenCV |
| Модель лица | MediaPipe FaceMesh |
| Визуализация | matplotlib |
| Данные | pandas |
| Математика | numpy |
| Статистика | scipy |
| Экран | screeninfo |
| Логирование | colorama |
| Python | 3.12.x |

---

## 3. Структура проекта

```
test-tracker-new-arch/
├── old_scripts/              # Оригинальные скрипты (app.py, tracker.py, charts.py)
├── assets/                   # Иконки (без изменений)
├── tests/                    # Папка результатов испытаний (без изменений)
├── requirements.txt          # Зависимости (без изменений)
├── PROFILING.md
├── MANIFEST.md               # Этот файл
├── README.md
│
└── src/                      # Новый исходный код
    ├── __init__.py
    ├── main.py               # Точка входа (создание Tk, запуск приложения)
    ├── config.py             # Все константы, настройки по умолчанию
    │
    ├── core/                 # Бизнес-логика трекера
    │   ├── __init__.py
    │   ├── camera.py         # Класс CameraManager — открытие, настройка, захват
    │   ├── face_detector.py  # Класс FaceDetector — обёртка MediaPipe FaceMesh
    │   ├── calibration.py    # Класс Calibrator — 3-точечная калибровка
    │   ├── gaze_calculator.py# Класс GazeCalculator — расчёт координат + сглаживание
    │   ├── blink_detector.py # Класс BlinkDetector — EAR + подсчёт морганий
    │   ├── fixation_detector.py # Класс FixationDetector — обнаружение фиксаций
    │   ├── tracker_engine.py # Класс TrackerEngine — главный цикл (threading)
    │   └── testing/          # Режимы тестирования
    │       ├── __init__.py
    │       ├── base_test.py  # Абстрактный базовый класс теста
    │       ├── square_test.py# Тестирование по квадрату (клавиша t)
    │       ├── cross_test.py # Тестирование по кресту (клавиша i)
    │       └── moving_test.py# Динамическое тестирование (клавиша u)
    │
    ├── models/               # Модели данных
    │   ├── __init__.py
    │   ├── state.py          # Enum-ы состояний: TrackerState, CalibrationStage
    │   ├── gaze_data.py      # Dataclass GazeRecord, FixationRecord — структуры данных
    │   └── session.py        # Класс Session — управление папками, счётчиками, записью
    │
    ├── views/                # GUI-окна (tkinter)
    │   ├── __init__.py
    │   ├── base_window.py    # BaseWindow — общие методы: центрирование, разделители, стили
    │   ├── main_menu.py      # MainMenuWindow — главное меню (3 кнопки + выход)
    │   ├── tracker_config.py # TrackerConfigWindow — конфигурация запуска трекера
    │   ├── file_selection.py # FileSelectionWindow — выбор папки и изображения
    │   ├── charts_config.py  # ChartsConfigWindow — конфигурация графиков
    │   └── help_window.py    # HelpWindow — окно справки
    │
    ├── charts/               # Визуализации (matplotlib)
    │   ├── __init__.py
    │   ├── base_chart.py     # BaseChart — общая логика: загрузка данных, фиксации, сохранение
    │   ├── scatter_plot.py   # ScatterPlotChart — диаграмма рассеивания (pictures + testing)
    │   ├── heatmap.py        # HeatmapChart — тепловая карта
    │   └── histogram.py      # HistogramChart — гистограмма радиусов
    │
    └── utils/                # Утилиты
        ├── __init__.py
        ├── logger.py         # Единый логгер (colorama) — одна функция для всего проекта
        ├── file_io.py        # Чтение/запись данных (CSV с заголовками, буферизация)
        └── platform_utils.py # Определение ОС, пути к иконкам, CAP_DSHOW
```

---

## 4. Детальное описание модулей

### 4.1. `config.py` — Конфигурация и константы

Все магические числа и настройки по умолчанию собраны в одном месте.

```python
# Окна GUI
MAIN_WINDOW_SIZE = (350, 370)
CONFIG_WINDOW_SIZE = (550, 840)
FILE_SELECTION_WINDOW_SIZE = (550, 380)
CHARTS_WINDOW_SIZE = (550, 370)
HELP_WINDOW_SIZE = (800, 550)

# Трекер
DEFAULT_CAMERA_PORT = 0
CAMERA_OPEN_TIMEOUT_SEC = 100
STANDARD_RESOLUTIONS = ["1280x720", "1920x1080", "2560x1440", "3840x2160", "640x480", "800x600", "1280x960"]
SCAN_RESOLUTIONS = [(3840,2160),(2560,1440),(1920,1080),(1600,900),(1280,720),(1024,576),(800,600),(640,480),(320,240)]
AVAILABLE_CAMERAS = [0, 1, 2]
AVAILABLE_TIMINGS = [5, 10, 15, 20, 25, 30, 40, 50, 60, 120]

# Сглаживание
DEFAULT_MA_THRESHOLD = 0.65
DEFAULT_MA_WIDTH = 5
DEFAULT_EXP_ALPHA = 0.5
MA_THRESHOLD_OPTIONS = [0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85]
MA_WIDTH_OPTIONS = [2, 3, 4, 5, 6, 7, 8, 9]
EXP_ALPHA_OPTIONS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]

# Зона взгляда
MIN_GAZE_RADIUS = 10
MAX_GAZE_RADIUS = 60
GAZE_AREA_COLOR_NORMAL = (0, 255, 0)
GAZE_AREA_COLOR_FIXATION = (0, 0, 255)
GAZE_AREA_BORDER_NORMAL = 2
GAZE_AREA_BORDER_FIXATION = 4

# EAR (моргания)
EAR_BLINK_THRESHOLD = 0.21
EAR_CONSEC_FRAMES = 2

# Фиксации
FIXATION_MIN_DURATION_SEC = 0.3
FIXATION_AREA_RADIUS_PX = 150

# Тестирование
STATIC_TEST_TARGET_DURATION_SEC = 3
MOVING_TEST_DURATION_SEC = 5
TARGET_RADIUS_SCALE = 0.0390625  # 100px при ширине 2560

# Указатель за экраном
OFFSCREEN_MAX_DISTANCE = 3500
OFFSCREEN_MIN_RADIUS = 10
OFFSCREEN_MAX_RADIUS = 50

# Графики
SCATTER_MAX_POINT_AREA = 3000
FIXATION_MAX_AREA = 100_000_000
HEATMAP_BW_METHOD = 0.1
HEATMAP_SIGMA = 3
CHART_DPI = 300

# Калибровочные точки
SIZE_FACTORS = [0.9, 0.8, 0.5]

# Обратный отсчёт
COUNTDOWN_STEPS = [3, 2, 1, 0]
COUNTDOWN_DELAY_MS = 500

# FaceMesh индексы
LEFT_EYE_INDICES = [468, 33, 160, 158, 133, 153, 144]
RIGHT_EYE_INDICES = [473, 362, 385, 387, 263, 373, 380]
LEFT_PUPIL_IDX = 468
RIGHT_PUPIL_IDX = 473
NOSE_IDX = 1
```

### 4.2. `models/state.py` — Конечный автомат

```
TrackerState (enum):
    INITIALIZING    → камера открывается, loader на экране
    CALIBRATING     → 3 этапа калибровки (CENTER, LEFT_TOP, RIGHT_BOTTOM)
    TRACKING        → основной режим (расчёт взгляда, фиксации, моргания)
    TESTING_SQUARE  → статическое тестирование по квадрату
    TESTING_CROSS   → статическое тестирование по кресту
    TESTING_MOVING  → динамическое тестирование
    PICTURE_TEST    → испытание с изображением
    COUNTDOWN       → обратный отсчёт перед испытанием
    FINISHED        → трекер завершил работу

CalibrationStage (enum):
    CENTER          → focused=0: смотрим в центр
    LEFT_TOP        → focused=1: смотрим в левый верхний угол
    RIGHT_BOTTOM    → focused=2: смотрим в правый нижний угол
    DONE            → focused=3: калибровка завершена
```

Переходы состояний:

```
INITIALIZING ──[камера открыта]──► CALIBRATING (CENTER)
CALIBRATING (CENTER) ──[пробел]──► CALIBRATING (LEFT_TOP)
CALIBRATING (LEFT_TOP) ──[пробел]──► CALIBRATING (RIGHT_BOTTOM)
CALIBRATING (RIGHT_BOTTOM) ──[пробел]──► TRACKING
TRACKING ──[t]──► TESTING_SQUARE
TRACKING ──[i]──► TESTING_CROSS
TRACKING ──[u]──► TESTING_MOVING
TRACKING ──[picture_test + calibrated]──► COUNTDOWN ──► PICTURE_TEST
TESTING_* ──[завершение]──► FINISHED
PICTURE_TEST ──[таймер истёк]──► FINISHED
Любое состояние ──[q]──► FINISHED
Любое состояние ──[k]──► CALIBRATING (CENTER)
```

### 4.3. `models/gaze_data.py` — Модели данных

```python
@dataclass
class GazeRecord:
    x: int
    y: int
    radius: int
    timestamp: int
    time_str: str
    target_x: int | None = None   # Только для тестирования
    target_y: int | None = None

@dataclass
class FixationRecord:
    mean_x: int
    mean_y: int
    radius: int
    duration: float
    variance: float
    std_dev: float
```

### 4.4. `models/session.py` — Управление сессией

Класс `Session` инкапсулирует:
- Генерацию имени папки (`gazeTracktionN`, `Test_gazeTracktionN`, и т.д.)
- Создание папки на диске
- **Буферизацию** данных `GazeRecord` и `FixationRecord` в списках
- Метод `flush()` — запись всех буферизованных данных в файлы при завершении
- Сохранение `res.txt` и `image.png`

**Ключевое улучшение**: вместо записи в файл на каждом кадре, данные копятся в `List[GazeRecord]` и записываются одним вызовом при завершении сессии.

### 4.5. `core/camera.py` — Управление камерой

```python
class CameraManager:
    def open(port, use_dshow, cam_resolution) → cv2.VideoCapture
    def read_frame() → tuple[bool, np.ndarray]
    def release()
    def get_supported_resolutions(port) → list[str]  # Статический метод
```

- Показ loader-экрана (чёрный фон с "loading, wait...")
- Таймаут подключения с обработкой ошибок
- Проверка `cam.isOpened()` и `success` при `cam.read()`

### 4.6. `core/face_detector.py` — Обёртка FaceMesh

```python
class FaceDetector:
    def __init__():  # Создание FaceMesh(refine_landmarks=True)
    def detect(rgb_frame) → landmarks | None
    def close()
```

### 4.7. `core/calibration.py` — Калибровка

```python
class Calibrator:
    stage: CalibrationStage
    left_top: tuple[float, float] | None
    right_bottom: tuple[float, float] | None
    nose_calibration: tuple[int, int] | None

    def process_space_press(left_eye, right_eye, nose) → CalibrationStage
    def get_pupil_midpoint(left_eye, right_eye) → tuple[float, float]
    def reset()
    def is_done → bool
    def draw_calibration_ui(frame, screen_w, screen_h)
```

### 4.8. `core/gaze_calculator.py` — Расчёт взгляда

```python
class GazeCalculator:
    def __init__(screen_w, screen_h, ma_threshold, ma_width, exp_alpha)
    def calculate(left_eye, right_eye, calibration) → GazeResult
    def reset()

@dataclass
class GazeResult:
    x: int                # Финальная сглаженная X
    y: int                # Финальная сглаженная Y
    radius: int           # Радиус зоны взгляда
    is_on_screen: bool    # Попадает ли на экран
```

Внутри:
1. Линейная интерполяция (как в оригинале)
2. MA-сглаживание (deque + threshold)
3. EXP-сглаживание
4. Расчёт радиуса (std → spread → clamp)

### 4.9. `core/blink_detector.py` — Обнаружение морганий

```python
class BlinkDetector:
    blink_count: int
    def update(left_eye_landmarks, right_eye_landmarks) → int  # Возвращает текущий счётчик
    @staticmethod
    def _calculate_ear(eye_landmarks) → float
```

### 4.10. `core/fixation_detector.py` — Обнаружение фиксаций

```python
class FixationDetector:
    def update(gaze_x, gaze_y, screen_w, screen_h) → FixationRecord | None
    def reset()
    @property
    def is_fixating → bool
```

Возвращает `FixationRecord` при завершении фиксации (когда взгляд выходит за FIXATION_AREA_RADIUS). Если фиксация ещё не завершена — возвращает `None`. Свойство `is_fixating` указывает, нужно ли менять цвет зоны взгляда на красный.

### 4.11. `core/tracker_engine.py` — Главный цикл

**Ключевой модуль**. Объединяет все компоненты core в единый покадровый цикл.

```python
class TrackerEngine:
    def __init__(config: TrackerConfig)
    def start()       # Запускает цикл в текущем потоке (вызывается из Thread)
    def request_stop() # Потокобезопасный запрос на остановку
    def get_result() → SessionResult  # Возвращает данные после завершения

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
```

Цикл `start()` повторяет оригинальную логику:
1. Захват кадра → flip → resize → canvas
2. FaceMesh на кадре камеры (не canvas!)
3. Если лицо найдено: draw_landmarks, calibrate / calculate_gaze / blink / fixation
4. Обработка клавиш (waitKey)
5. Тестирование / показ изображения
6. cv2.imshow

**Отличие от оригинала**: `request_stop()` — потокобезопасный метод для остановки из GUI (через `threading.Event`).

### 4.12. `core/testing/` — Режимы тестирования

```python
class BaseTest(ABC):
    def __init__(screen_w, screen_h, folder_path, session)
    @abstractmethod
    def update(frame, elapsed_time) → bool  # True = тест завершён
    @abstractmethod
    def get_current_target() → tuple[int, int] | None

class SquareTest(BaseTest):    # 4 позиции по 3 сек, клавиша 't'
class CrossTest(BaseTest):     # 8 позиций по 3 сек, клавиша 'i'
class MovingTest(BaseTest):    # Линейная интерполяция 5 сек, клавиша 'u'
```

### 4.13. `views/base_window.py` — Базовый класс окон

```python
class BaseWindow:
    def center_window(window, width, height, y_offset=0)
    def create_separator(parent)
    def create_labeled_combobox(parent, label, values, default) → ttk.Combobox
    def create_checkbox(parent, text, variable) → tk.Checkbutton
```

### 4.14. `views/main_menu.py` — Главное меню

```python
class MainMenuWindow(BaseWindow):
    def __init__(root, callbacks: dict)
    def show()
    def hide()
```

`callbacks` содержит функции: `on_test_tracker`, `on_apply_tracker`, `on_charts`, `on_exit`.

### 4.15. `views/tracker_config.py` — Конфигурация трекера

```python
class TrackerConfigWindow(BaseWindow):
    def __init__(root, picture_test: bool, file_path: str, callbacks: dict)
    def get_config() → TrackerConfig
    def show()
    def close()
```

Вся логика сбора параметров из виджетов — внутри `get_config()`.

### 4.16. `views/file_selection.py` — Выбор файлов

```python
class FileSelectionWindow(BaseWindow):
    def __init__(root, callbacks: dict)
    def show()
    def close()
```

### 4.17. `views/charts_config.py` — Конфигурация графиков

```python
class ChartsConfigWindow(BaseWindow):
    def __init__(root, callbacks: dict)
    def show()
    def close()
    def update_ui()
```

### 4.18. Модуль `charts/` — Визуализации

```python
class BaseChart:
    @staticmethod
    def get_folder_number(path) → int | None
    @staticmethod
    def load_gaze_data(path) → pd.DataFrame
    @staticmethod
    def load_fixation_data(path) → pd.DataFrame
    @staticmethod
    def draw_fixations(ax, df_fix, width, height)  # Общий код фиксаций
    def save_and_show(fig, path)

class ScatterPlotChart(BaseChart):
    def plot_pictures(folder_path, width, height, fixations, alpha_bg, alpha_gaze, title, xlabel, ylabel)
    def plot_testing(folder_path, width, height, fixations)
    def plot_testing_moving(folder_path, width, height, fixations, heatmap)

class HeatmapChart(BaseChart):
    def plot(folder_path, width, height, title, xlabel, ylabel)

class HistogramChart(BaseChart):
    def plot(folder_path, title, xlabel, ylabel)
```

Визуализация фиксаций (Circle с gradient colormap + легенда) вынесена в `BaseChart.draw_fixations()` — **устранение дублирования**.

---

## 5. Управление потоками

```
┌──────────────────────────────────────────────────────────┐
│                    ГЛАВНЫЙ ПОТОК (tkinter)                 │
│                                                            │
│  MainMenuWindow ──► TrackerConfigWindow ──► start_tracker()│
│                                              │             │
│                                    ┌─────────▼──────────┐  │
│                                    │  threading.Thread   │  │
│                                    │  target=engine.start│  │
│                                    │                     │  │
│                                    │  TrackerEngine      │  │
│                                    │  (OpenCV цикл)      │  │
│                                    └─────────┬──────────┘  │
│                                              │             │
│  root.after(100, check_tracker_done)  ◄──────┘             │
│       │                                                    │
│       ▼ tracker_thread.is_alive() == False                 │
│  engine.get_result() → построение графиков                 │
└──────────────────────────────────────────────────────────┘
```

- `start_tracker()` создаёт `TrackerEngine` и запускает его в `threading.Thread`
- GUI остаётся отзывчивым: окно трекера скрывается (`withdraw`)
- `root.after(100, check_tracker_done)` — опрос завершения трекера
- После завершения: `engine.get_result()` → построение графиков

**Важно**: OpenCV `imshow` и `waitKey` работают в потоке трекера, а не в потоке tkinter. Это безопасно, т.к. OpenCV имеет собственный event loop.

---

## 6. Буферизация файлового I/O

### Было (на каждом кадре):
```python
with open(f'{path}/gaze{n}.txt', 'a') as file:
    file.write(f'{x},{y},{r},{ts},{time}\n')
```

### Стало:
```python
# В цикле — только добавление в список:
session.add_gaze_record(GazeRecord(x, y, radius, timestamp, time_str, target_x, target_y))

# При завершении — одна запись:
session.flush()  # Записывает все данные в CSV за один вызов
```

Формат файлов сохраняется для обратной совместимости (без заголовков CSV), но внутри используются dataclass-ы.

---

## 7. Обработка ошибок

| Точка | Ошибка | Обработка |
|---|---|---|
| `CameraManager.open()` | Камера не открылась / таймаут | `messagebox.showerror` + return None |
| `CameraManager.read_frame()` | `success == False` | Пропуск кадра; после N неудач — завершение |
| `cv2.imread()` | Файл не найден / повреждён | `messagebox.showerror` перед запуском |
| `calculate_EAR()` | Деление на 0 (C == 0) | `return 0.0` (глаз закрыт) |
| `calculate_gaze()` | `right_bottom - left_top == 0` | Пропуск кадра с логом |
| Парсинг файлов в Charts | Пустой файл / неверный формат | `try/except` + сообщение пользователю |
| `int(cameraslist.get())` | Нечисловой ввод | Валидация перед использованием |
| `res.txt` не найден | `FileNotFoundError` | `messagebox.showwarning` |

---

## 8. Навигация между окнами (без изменений)

Паттерн **withdraw/deiconify** сохраняется полностью:

```
MainMenuWindow ──[Испытать]──► TrackerConfigWindow
               ──[Применить]──► FileSelectionWindow ──[Далее]──► TrackerConfigWindow
               ──[Графики]──► ChartsConfigWindow
               ──[Завершить]──► root.destroy()

TrackerConfigWindow ──[Назад]──► MainMenuWindow
                    ──[Запустить]──► TrackerEngine (thread)

FileSelectionWindow ──[Назад]──► MainMenuWindow

ChartsConfigWindow ──[Назад]──► MainMenuWindow
```

Каждый `*Window` вызывает `root.withdraw()` при открытии и `root.deiconify()` при закрытии.

---

## 9. Класс-координатор AppController

Вместо God Object `EyeTrackerApp` появляется тонкий координатор:

```python
class AppController:
    def __init__(root):
        self.root = root
        self.charts = ChartsManager()  # Объединяет ScatterPlot, Heatmap, Histogram
        self.folder_path = ...
        self.show_main_menu()

    def show_main_menu()
    def show_test_tracker(picture_test=False)
    def show_apply_tracker()
    def show_charts()
    def start_tracker(config: TrackerConfig)
    def on_tracker_finished(result: SessionResult)
```

Он не строит UI напрямую, а делегирует это соответствующим `*Window`-классам, передавая им callback-и.

---

## 10. Совместимость форматов файлов

Формат выходных файлов **идентичен оригиналу** для обратной совместимости:

| Файл | Формат строки |
|---|---|
| `gazeN.txt` (picture) | `x,y,radius,timestamp,time` |
| `gazeN.txt` (static test) | `x,y,radius,target_x,target_y,timestamp,time` |
| `gazeN.txt` (moving test) | `x,y,radius,target_x,target_y,timestamp,time` |
| `fixN.txt` | `mean_x,mean_y,radius,duration,variance,std_dev` |
| `res.txt` | `(width,height)` |
| `image.png` | — |

Имена папок: `gazeTracktionN`, `Test_gazeTracktionN`, `TestX_gazeTracktionN`, `TestM_gazeTracktionN` — без изменений (включая опечатку `Tracktion`).

---

## 11. Этапы реализации

### Этап 1: Фундамент ✅
**Что делаем:**
- [x] Создание структуры папок и файлов
- [x] `config.py` — все константы
- [x] `utils/logger.py` — единый логгер
- [x] `utils/platform_utils.py` — кросс-платформенные утилиты
- [x] `utils/file_io.py` — чтение/запись данных
- [x] `models/state.py` — enum состояний
- [x] `models/gaze_data.py` — dataclass-ы данных
- [x] `models/session.py` — управление сессией

### Этап 2: Ядро трекера ✅
**Что делаем:**
- [x] `core/camera.py` — управление камерой
- [x] `core/face_detector.py` — MediaPipe обёртка
- [x] `core/calibration.py` — калибровка
- [x] `core/gaze_calculator.py` — расчёт взгляда + сглаживание
- [x] `core/blink_detector.py` — EAR + моргания
- [x] `core/fixation_detector.py` — фиксации

### Этап 3: Режимы и движок ✅
**Что делаем:**
- [x] `core/testing/base_test.py` — базовый класс тестирования
- [x] `core/testing/square_test.py` — тест по квадрату
- [x] `core/testing/cross_test.py` — тест по кресту
- [x] `core/testing/moving_test.py` — динамический тест
- [x] `core/tracker_engine.py` — главный цикл со всей бизнес-логикой

### Этап 4: GUI ✅
**Что делаем:**
- [x] `views/base_window.py` — базовый класс
- [x] `views/main_menu.py` — главное меню
- [x] `views/tracker_config.py` — конфигурация трекера
- [x] `views/file_selection.py` — выбор файлов
- [x] `views/charts_config.py` — конфигурация графиков
- [x] `views/help_window.py` — справка
- [x] `src/main.py` + `AppController` — точка входа и координатор

### Этап 5: Графики ✅
**Что делаем:**
- [x] `charts/base_chart.py` — общая логика
- [x] `charts/scatter_plot.py` — scatter (pictures + testing + testingM)
- [x] `charts/heatmap.py` — тепловая карта
- [x] `charts/histogram.py` — гистограмма

### Этап 6: Интеграция и проверка ✅
**Что делаем:**
- [x] Интеграция всех модулей
- [x] Перенос старых скриптов в old_scripts/
- [x] Проверка синтаксиса и импортов всех модулей
- [x] Все 35 файлов компилируются без ошибок

---

## 12. Критерии готовности

1. Приложение запускается через `python src/main.py`
2. Визуально идентично оригиналу (те же окна, кнопки, расположение)
3. Все режимы работают: испытание, применение, тестирование (t/i/u), графики
4. Формат выходных файлов совместим с оригиналом
5. GUI не блокируется при работе трекера
6. Нет дублирования кода
7. Все константы вынесены в config.py
8. Ошибки обрабатываются с информативными сообщениями

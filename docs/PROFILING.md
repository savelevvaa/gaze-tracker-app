# Профайлинг приложения Gaze Tracker App v2.0 (Новая архитектура)

> Документ описывает полную архитектуру, алгоритмы и устройство переписанного
> десктопного приложения для айтрекинга взгляда пользователя.
> Является контекстным справочником для разработчиков, продолжающих работу над проектом.

---

## 1. Общее описание

**Gaze Tracker App v2.0** — полностью переписанная версия оригинального приложения для сбора, записи и визуализации данных о движении взгляда пользователя на экране. Приложение сохраняет 100% функциональности и визуального поведения оригинала, но построено на чистой модульной архитектуре с разделением ответственностей.

### Основные возможности (идентичны v1.0)

| Функция | Описание |
|---------|----------|
| **Испытание трекера** | Запуск трекера без привязки к изображению (отладочный режим, видна камера) |
| **Применение трекера** | Запуск трекера с выбранным изображением — запись взгляда пользователя на конкретную картинку |
| **Тестирование по целям** | Три режима: статичные цели по квадрату (`t`), по кресту (`i`), динамическая цель (`u`) |
| **Обнаружение морганий** | Подсчёт морганий через метрику EAR (Eye Aspect Ratio) |
| **Обнаружение фиксаций** | Определение точек длительной фиксации взгляда (по радиусу и времени) |
| **Визуализации** | Диаграмма рассеивания, тепловая карта, гистограмма радиусов — строятся по записанным данным |
| **Калибровка** | Трёхточечная калибровка: центр, левый верхний угол, правый нижний угол |

### Ключевые отличия от v1.0

| Что изменилось | v1.0 (old) | v2.0 (new) |
|---|---|---|
| Архитектура | 3 монолитных класса в 3 файлах | 35 модулей в 6 пакетах (слоёная архитектура) |
| Потоки | Трекер блокирует GUI | tkinter приостанавливается (`root.quit()`), трекер выполняется в главном потоке, затем `root.mainloop()` возобновляется |
| Состояние | 10+ булевых флагов | `Enum`-ы: `TrackerState` (9 состояний), `CalibrationStage` (4 стадии) |
| Запись данных | `open/write/close` на каждом кадре (~30 раз/сек) | Буфер в памяти (`list`), один `flush()` при завершении |
| Конфигурация | Магические числа в коде (~50+) | ~100 именованных констант в `config.py` |
| Дублирование | `log()` × 3, запись фиксаций × 3, фиксации на графиках × 3 | Одна функция `log()`, один `Session.add_fixation_record()`, один `draw_fixations()` |
| Обработка ошибок | Почти отсутствует | `try/except` + `messagebox` + валидация во всех критических точках |
| GUI | God Object `EyeTrackerApp` (1054 строки, ~30 методов) | `AppController` (координатор) + 6 отдельных классов окон |
| Формат данных | f-строки с прямой записью | `dataclass`-ы `GazeRecord`, `FixationRecord` |

---

## 2. Архитектура

### 2.1. Общая схема пакетов

```
src/                          # Корень нового приложения
├── main.py                   # Точка входа + класс AppController
├── config.py                 # Центральный конфигурационный модуль
│
├── core/                     # Слой бизнес-логики трекера
│   ├── camera.py             #   CameraManager
│   ├── face_detector.py      #   FaceDetector
│   ├── calibration.py        #   Calibrator
│   ├── gaze_calculator.py    #   GazeCalculator
│   ├── blink_detector.py     #   BlinkDetector
│   ├── fixation_detector.py  #   FixationDetector
│   ├── tracker_engine.py     #   TrackerEngine (главный цикл)
│   └── testing/              #   Режимы тестирования
│       ├── base_test.py      #     BaseTest (ABC)
│       ├── square_test.py    #     SquareTest
│       ├── cross_test.py     #     CrossTest
│       └── moving_test.py    #     MovingTest
│
├── models/                   # Слой моделей данных
│   ├── state.py              #   TrackerState, CalibrationStage (Enum)
│   ├── gaze_data.py          #   GazeRecord, FixationRecord, GazeResult (dataclass)
│   └── session.py            #   Session (буферизация + файловый I/O)
│
├── views/                    # Слой представления (GUI)
│   ├── base_window.py        #   BaseWindow (утилиты окон)
│   ├── main_menu.py          #   MainMenuWindow
│   ├── tracker_config.py     #   TrackerConfigWindow
│   ├── file_selection.py     #   FileSelectionWindow
│   ├── charts_config.py      #   ChartsConfigWindow
│   └── help_window.py        #   HelpWindow
│
├── charts/                   # Слой визуализаций
│   ├── base_chart.py         #   Общие функции загрузки данных и отрисовки
│   ├── scatter_plot.py       #   ScatterPlotChart
│   ├── heatmap.py            #   HeatmapChart
│   └── histogram.py          #   HistogramChart
│
└── utils/                    # Утилиты
    ├── logger.py             #   Единый цветной логгер (colorama)
    ├── file_io.py            #   Чтение/запись файлов данных
    └── platform_utils.py     #   Кросс-платформенные хелперы
```

### 2.2. Диаграмма зависимостей между слоями

```
┌─────────────────────────────────────────────────────────────┐
│                      main.py (AppController)                 │
│  Точка входа. Координирует навигацию между окнами.           │
│  Создаёт TrackerEngine, запускает на главном потоке, строит графики.│
├─────────────────┬────────────────┬──────────────────────────┤
│                 │                │                          │
│     views/      │    core/       │    charts/               │
│ (GUI-окна)      │ (бизнес-      │ (визуализации)           │
│                 │  логика)       │                          │
│ MainMenuWindow  │ TrackerEngine  │ ScatterPlotChart         │
│ TrackerConfig   │   ├ Camera     │ HeatmapChart             │
│ FileSelection   │   ├ FaceDetect │ HistogramChart           │
│ ChartsConfig    │   ├ Calibrator │                          │
│ HelpWindow      │   ├ GazeCalc   │                          │
│                 │   ├ BlinkDet   │                          │
│                 │   ├ FixatDet   │                          │
│                 │   └ testing/*  │                          │
├─────────────────┴────────────────┴──────────────────────────┤
│                     models/ + utils/ + config.py             │
│  GazeRecord, FixationRecord, GazeResult, Session,            │
│  TrackerState, CalibrationStage, log(), file_io              │
└─────────────────────────────────────────────────────────────┘
```

**Правило зависимостей**: стрелки всегда направлены вниз — `views` и `core` зависят от `models`/`utils`/`config`, но **не** друг от друга напрямую. Единственная точка связи между ними — `AppController` в `main.py`.

### 2.3. Связи между модулями

- `main.py` импортирует классы окон из `views/`, `TrackerEngine` из `core/`, классы графиков из `charts/`.
- `core/tracker_engine.py` импортирует все подмодули `core/` (camera, face_detector, calibration, и т.д.) и `models/` (state, gaze_data, session).
- `charts/` зависят только от `utils/file_io` (для загрузки данных) и `config.py`.
- `views/` зависят от `config.py`, `core/camera.py` (сканирование разрешений), `core/tracker_engine.py` (dataclass `TrackerConfig`).
- Все модули зависят от `utils/logger.py` (единый логгер) и `config.py` (константы).
- Обмен данными между трекером и графиками — через **файловую систему** (совместимость с v1.0), но внутри трекера данные хранятся в **буфере Session** (списки `GazeRecord`/`FixationRecord`).

---

## 3. Технологический стек

| Назначение | Библиотека | Версия | Роль в проекте |
|-----------|-----------|--------|----------------|
| **GUI** | tkinter (stdlib) | — | Все окна, кнопки, чекбоксы, комбобоксы |
| **Изображения в GUI** | Pillow | 11.1.0 | Загрузка PNG для иконок в tkinter |
| **Компьютерное зрение** | OpenCV | 4.11.0.86 | Захват камеры, обработка кадров, окно трекера |
| **Модель лица** | MediaPipe | 0.10.18 | FaceMesh: 478 ключевых точек лица |
| **Визуализация** | matplotlib | 3.10.0 | Диаграммы, тепловые карты, гистограммы |
| **Данные** | pandas | 2.2.3 | DataFrame для агрегации данных при построении графиков |
| **Математика** | numpy | 1.26.4 | Массивы, std, mean, sqrt |
| **Статистика** | scipy | 1.15.2 | `gaussian_kde`, `distance.euclidean`, `gaussian_filter` |
| **Экран** | screeninfo | 0.8.1 | Определение разрешения мониторов |
| **Логирование** | colorama | 0.4.6 | Цветной вывод логов в консоль |
| **Python** | CPython | 3.12.x | Основной интерпретатор |

---

## 4. Конфигурационный модуль (`config.py`)

Все магические числа и настройки по умолчанию вынесены в один файл `src/config.py`. Он содержит **~100 именованных констант**, сгруппированных по категориям:

| Категория | Примеры констант | Количество |
|-----------|------------------|------------|
| Платформа | `IS_WINDOWS`, `IS_MACOS`, `SYSTEM_NAME` | 3 |
| Пути к ресурсам | `ICON_ICO_PATH`, `ICON_PNG_PATH` | 2 |
| Размеры окон GUI | `MAIN_WINDOW_SIZE`, `CONFIG_WINDOW_SIZE`, ... | 5 |
| Камера | `AVAILABLE_CAMERAS`, `CAMERA_OPEN_TIMEOUT_SEC`, `SCAN_RESOLUTIONS`, ... | 5 |
| Тайминги | `AVAILABLE_TIMINGS` | 1 |
| MA-сглаживание | `DEFAULT_MA_THRESHOLD`, `DEFAULT_MA_WIDTH`, `MA_THRESHOLD_OPTIONS`, ... | 4 |
| EXP-сглаживание | `DEFAULT_EXP_ALPHA`, `EXP_ALPHA_OPTIONS` | 2 |
| Зона взгляда | `MIN_GAZE_RADIUS`, `MAX_GAZE_RADIUS`, `GAZE_AREA_COLOR_*`, `GAZE_AREA_BORDER_*` | 6 |
| EAR (моргания) | `EAR_BLINK_THRESHOLD`, `EAR_CONSEC_FRAMES` | 2 |
| Фиксации | `FIXATION_MIN_DURATION_SEC`, `FIXATION_AREA_RADIUS_PX` | 2 |
| Тестирование | `STATIC_TEST_TARGET_DURATION_SEC`, `SQUARE_TEST_POSITIONS`, `CROSS_TEST_POSITIONS`, ... | 8 |
| Указатель за экраном | `OFFSCREEN_MAX_DISTANCE`, `OFFSCREEN_MIN_RADIUS`, `OFFSCREEN_MAX_RADIUS` | 3 |
| Обратный отсчёт | `COUNTDOWN_STEPS`, `COUNTDOWN_DELAY_MS` | 2 |
| FaceMesh индексы | `LEFT_EYE_INDICES`, `RIGHT_EYE_INDICES`, `LEFT_PUPIL_IDX`, `RIGHT_PUPIL_IDX`, `NOSE_IDX` | 5 |
| Графики | `SCATTER_MAX_POINT_AREA`, `FIXATION_MAX_AREA`, `CHART_DPI=150`, `CHART_JPEG_QUALITY=95`, `SESSION_IMAGE_JPEG_QUALITY=92`, `HEATMAP_*`, ... | 15 |
| Прозрачность | `ALPHA_BG_OPTIONS`, `ALPHA_GAZE_OPTIONS`, `DEFAULT_ALPHA_*` | 4 |
| Масштабирование | `SIZE_FACTORS` | 1 |
| Устойчивость | `MAX_CONSECUTIVE_READ_FAILURES` | 1 |

Каждая константа имеет осмысленное имя — например, `EAR_BLINK_THRESHOLD = 0.21` вместо просто `0.21` в коде.

---

## 5. Модели данных (`models/`)

### 5.1. Конечный автомат (`state.py`)

Заменяет хаотичные булевы флаги оригинала (`testing`, `testingX`, `testingMove`, `calibrated`, `focused`, `img_read`, ...) двумя чёткими перечислениями:

**`TrackerState`** — 9 взаимоисключающих состояний трекера:

```
INITIALIZING       Камера открывается, на экране loader
CALIBRATING        Калибровка (3 этапа)
TRACKING           Основной режим: расчёт взгляда, фиксации, моргания
TESTING_SQUARE     Статическое тестирование по квадрату (клавиша t)
TESTING_CROSS      Статическое тестирование по кресту (клавиша i)
TESTING_MOVING     Динамическое тестирование (клавиша u)
PICTURE_COUNTDOWN  Обратный отсчёт перед испытанием с изображением
PICTURE_TEST       Испытание с изображением
FINISHED           Трекер завершил работу
```

**`CalibrationStage`** — 4 стадии калибровки:

```
CENTER        focused=0: смотрим в центр
LEFT_TOP      focused=1: смотрим в левый верхний угол
RIGHT_BOTTOM  focused=2: смотрим в правый нижний угол
DONE          focused=3: калибровка завершена
```

Стадия `CalibrationStage` имеет метод `next()`, который возвращает следующую стадию — тем самым переходы по стадиям гарантированно последовательны.

**Диаграмма переходов состояний:**

```
INITIALIZING ──[камера открыта]──► CALIBRATING (CENTER)
    │
    ▼
CALIBRATING (CENTER) ──[пробел]──► CALIBRATING (LEFT_TOP)
CALIBRATING (LEFT_TOP) ──[пробел]──► CALIBRATING (RIGHT_BOTTOM)
CALIBRATING (RIGHT_BOTTOM) ──[пробел]──► TRACKING
    │
    ▼
TRACKING ──[t]──► TESTING_SQUARE ──[все цели показаны]──► FINISHED
         ──[i]──► TESTING_CROSS  ──[все цели показаны]──► FINISHED
         ──[u]──► TESTING_MOVING ──[5 сек истекли]─────► FINISHED
         ──[picture_test + calibrated]──► PICTURE_COUNTDOWN ──► PICTURE_TEST
                                                                    │
                                                         [таймер истёк]
                                                                    ▼
                                                                FINISHED

Любое состояние ──[q]──► FINISHED
Любое состояние ──[k]──► CALIBRATING (CENTER)
```

### 5.2. Структуры данных (`gaze_data.py`)

Три `dataclass`-а с `slots=True` для оптимальной производительности:

```python
@dataclass(slots=True)
class GazeRecord:            # Одна запись взгляда (один кадр)
    x: int                   # Сглаженная координата X
    y: int                   # Сглаженная координата Y
    radius: int              # Радиус зоны взгляда (10–60 px)
    timestamp: int           # Unix timestamp
    time_str: str            # "MM:SS.mmm"
    target_x: int | None     # Координата цели X (только тестирование)
    target_y: int | None     # Координата цели Y (только тестирование)

@dataclass(slots=True)
class FixationRecord:        # Зарегистрированная фиксация
    mean_x: int              # Средняя X фиксации
    mean_y: int              # Средняя Y фиксации
    radius: int              # Радиус рассеивания (max расстояние от центра)
    duration: float          # Длительность в секундах
    variance: float          # Дисперсия расстояний
    std_dev: float           # Стандартное отклонение

@dataclass
class GazeResult:            # Результат расчёта взгляда на одном кадре
    x: int                   # Финальная сглаженная X
    y: int                   # Финальная сглаженная Y
    radius: int              # Радиус зоны
    is_on_screen: bool       # В пределах экрана?
    raw_x: float             # Несглаженная X (для отладки)
    raw_y: float             # Несглаженная Y (для отладки)
```

### 5.3. Сессия (`session.py`)

Класс `Session` инкапсулирует всё, что связано с одним испытанием:

1. **Создание папки** — автоматический подбор имени (`gazeTracktionN`, `Test_gazeTracktionN`, и т.д.) с инкрементом счётчика при коллизии.
2. **Буферизация** — данные взгляда и фиксаций хранятся в `list[GazeRecord]` и `list[FixationRecord]` в оперативной памяти.
3. **Метод `flush()`** — записывает все данные на диск одним вызовом. Вызывается при завершении сессии. Предотвращает повторную запись через флаг `_flushed`.
4. **Сохранение ресурсов** — методы `save_resolution()` (записывает `res.txt`) и `save_image()` (записывает `image.jpg`, JPEG quality=92).

**Ключевое улучшение**: в оригинале файл открывался/записывался/закрывался **на каждом кадре** (~30 раз/сек × длительность испытания). В v2.0 все данные буферизируются и записываются **одним блоком** при завершении.

---

## 6. Ядро трекера (`core/`)

### 6.1. Управление камерой (`camera.py` — `CameraManager`)

| Метод | Назначение |
|-------|-----------|
| `show_loader(screen_w, screen_h)` | Чёрный экран с "loading, wait..." по центру основного монитора |
| `open(port, use_dshow, cam_resolution, screen_w, screen_h)` | Подключение к камере с таймаутом и показом loader. Возвращает `bool` |
| `read_frame()` | Чтение одного кадра. Возвращает `(success, frame)` |
| `release()` | Освобождение камеры и уничтожение окон OpenCV |
| `get_supported_resolutions(port)` | Статический метод: сканирование поддерживаемых разрешений камеры (DirectShow) |

Обработка ошибок:
- Таймаут подключения (`CAMERA_OPEN_TIMEOUT_SEC = 100` сек) — при превышении возвращается `False` вместо `None`.
- Неудачное чтение кадра — вызывающий код считает `read_failures` и завершается после `MAX_CONSECUTIVE_READ_FAILURES = 30` подряд.

### 6.2. Обнаружение лица (`face_detector.py` — `FaceDetector`)

Тонкая обёртка над `mp.solutions.face_mesh.FaceMesh(refine_landmarks=True)`.

| Метод | Назначение |
|-------|-----------|
| `detect(rgb_frame)` | Обрабатывает RGB-кадр, возвращает `landmarks` первого лица или `None` |
| `close()` | Освобождение ресурсов FaceMesh |

FaceMesh обрабатывает **только кадр камеры** (не canvas целиком), чтобы лицо занимало достаточную долю изображения для надёжного обнаружения.

### 6.3. Калибровка (`calibration.py` — `Calibrator`)

Управляет 3-точечной калибровкой как конечным автоматом через `CalibrationStage`:

| Метод | Назначение |
|-------|-----------|
| `process_space_press(left_eye, right_eye, nose, cam_w, cam_h, offset_x, offset_y)` | Обработка пробела: фиксация координат зрачков и носа на текущей стадии |
| `draw_ui(frame)` | Рисует красную точку и инструкцию для текущей стадии |
| `reset()` | Сброс всех данных калибровки, возврат к стадии CENTER |
| `is_done` | Property: `True` если `stage == CalibrationStage.DONE` |

При калибровке сохраняются:
- `left_top_x/y` — нормализованные координаты средней точки зрачков при взгляде на левый верхний угол
- `right_bottom_x/y` — то же для правого нижнего угла
- `nose_calib_mean_x/y` — средние координаты кончика носа (маппированные в пиксели canvas)

### 6.4. Расчёт взгляда (`gaze_calculator.py` — `GazeCalculator`)

Воспроизводит оригинальный алгоритм, но в чистой изолированной форме.

**Пайплайн расчёта (на каждом кадре):**

```
Шаг 1: ЛИНЕЙНАЯ ИНТЕРПОЛЯЦИЯ
  pos_x = (left_eye.x + right_eye.x) / 2      ← среднее зрачков (нормализованное 0..1)
  frame_pos_x = (pos_x - left_top_x) * screen_w / (right_bottom_x - left_top_x)
  frame_pos_y = (pos_y - left_top_y) * screen_h / (right_bottom_y - left_top_y)

  Защита от деления на 0: если dx или dy < 1e-9 → возврат центра экрана.

Шаг 2: MA-СГЛАЖИВАНИЕ (скользящее среднее)
  deque с maxlen = ma_width (по умолчанию 5).
  Если новое значение отличается от текущего среднего более чем на
  screen_size * smooth_threshold (по умолчанию 0.65) → deque очищается
  (защита от выбросов при резком перемещении).
  Результат: smooth_x = mean(deque_x)

Шаг 3: EXP-СГЛАЖИВАНИЕ (экспоненциальное)
  exp_x = alpha * smooth_x + (1 - alpha) * prev_exp_x
  (по умолчанию alpha = 0.5).
  Делает перемещение зоны взгляда плавным.

Шаг 4: РАДИУС ЗОНЫ ВЗГЛЯДА
  std_x = стандартное отклонение значений в deque_x
  std_y = стандартное отклонение значений в deque_y
  spread = sqrt(std_x² + std_y²)
  radius = clamp(spread / 2, MIN_GAZE_RADIUS=10, MAX_GAZE_RADIUS=60)
```

Возвращает `GazeResult` с финальными координатами, радиусом и флагом `is_on_screen`.

| Метод | Назначение |
|-------|-----------|
| `calculate(left_eye, right_eye, lt_x, lt_y, rb_x, rb_y)` | Полный пайплайн → `GazeResult` |
| `reset()` | Очистка deque и EXP-состояния (при перекалибровке) |

### 6.5. Обнаружение морганий (`blink_detector.py` — `BlinkDetector`)

Стандартная метрика **EAR (Eye Aspect Ratio)**:

```
EAR = (A + B) / (2 * C)
  A = расстояние между верхним и нижним веком (вертикаль 1)
  B = расстояние между верхним и нижним веком (вертикаль 2)
  C = расстояние между внутренним и внешним углом глаза (горизонталь)
```

Логика:
- `avg_EAR < EAR_BLINK_THRESHOLD (0.21)` → `eye_closed_frames += 1`
- EAR восстанавливается + `eye_closed_frames >= EAR_CONSEC_FRAMES (2)` → `blink_count += 1`

**Улучшение v2.0**: защита от деления на ноль — если горизонтальное расстояние `C < 1e-6`, возвращается `EAR = 0.0`.

### 6.6. Обнаружение фиксаций (`fixation_detector.py` — `FixationDetector`)

Фиксация — период, когда взгляд удерживается в области с радиусом `FIXATION_AREA_RADIUS_PX (150 px)` дольше `FIXATION_MIN_DURATION_SEC (0.3 сек)`.

| Метод | Назначение |
|-------|-----------|
| `update(gaze_x, gaze_y, screen_w, screen_h)` | Обновление на каждом кадре. Возвращает `FixationRecord` при завершении фиксации, `None` — при продолжении |
| `is_fixating` | Property: `True` если текущая фиксация длится дольше порога (для смены цвета зоны взгляда) |
| `reset()` | Сброс текущей фиксации |

При завершении фиксации `_finalize_fixation()` вычисляет:
- Средние координаты (`mean_x`, `mean_y`)
- Расстояния каждой точки от средней
- Дисперсию и стандартное отклонение расстояний
- Радиус рассеивания (максимальное расстояние)

---

## 7. Режимы тестирования (`core/testing/`)

Все три режима наследуют от абстрактного `BaseTest`:

```python
class BaseTest(ABC):
    def __init__(screen_w, screen_h)    # Инициализация + aim_radius
    def update(frame, elapsed_time)     # Отрисовка цели, возврат True при завершении
    def get_current_target()            # Координаты текущей цели
    def _draw_target(frame, center, n)  # Общая отрисовка зелёной окружности с номером
```

### 7.1. SquareTest (клавиша `t`)

4 позиции по углам квадрата: `(0.25, 0.25)`, `(0.75, 0.25)`, `(0.75, 0.75)`, `(0.25, 0.75)`.
Каждая цель отображается `STATIC_TEST_TARGET_DURATION_SEC = 3` секунды.
После всех целей → `update()` возвращает `True`.

### 7.2. CrossTest (клавиша `i`)

8 позиций: чередование центра с углами — `центр → ЛВ → центр → ПВ → центр → ПН → центр → ЛН`.
Каждая по 3 секунды. Аналогичная логика.

### 7.3. MovingTest (клавиша `u`)

Цель перемещается из `(0.25w, 0.25h)` в `(0.75w, 0.75h)` за `MOVING_TEST_DURATION_SEC = 5` секунд по линейной интерполяции (`progress = elapsed / 5`).

---

## 8. Главный цикл (`tracker_engine.py` — `TrackerEngine`)

### 8.1. Конфигурация

`TrackerConfig` (dataclass) — передаётся из GUI при запуске трекера:

```python
@dataclass
class TrackerConfig:
    camera_port: int          # Порт камеры (0, 1, 2)
    resolution: str           # Разрешение окна ("1280x720")
    cam_resolution: str|None  # Разрешение камеры (опционально)
    use_dshow: bool           # Использовать DirectShow
    fixation_enabled: bool    # Включить обнаружение фиксаций
    blink_enabled: bool       # Включить обнаружение морганий
    picture_test: bool        # Режим испытания с изображением
    folder_path: str          # Путь к папке tests/
    file_path: str|None       # Путь к изображению
    duration: int             # Длительность испытания (сек)
    ma_threshold: float       # Пороговый коэффициент MA
    ma_width: int             # Ширина окна MA
    exp_alpha: float          # Коэффициент EXP
```

### 8.2. Инициализация (`__init__`)

```
TrackerEngine.__init__(config)
  ├── Парсинг разрешения (screen_w, screen_h)
  ├── Создание CameraManager()
  ├── Создание FaceDetector()
  ├── Создание Calibrator(screen_w, screen_h)
  ├── Создание GazeCalculator(screen_w, screen_h, ma_*, exp_*)
  ├── Создание BlinkDetector() [если blink_enabled]
  ├── Создание FixationDetector() [если fixation_enabled]
  ├── Инициализация threading.Event() для request_stop()
  └── Установка начального состояния: INITIALIZING
```

### 8.3. Покадровый цикл (`start`)

```
start()   [while not stop_event.is_set()]
  │
  ├── 1. ЗАХВАТ КАДРА
  │     camera.read_frame() → (success, raw_frame)
  │     Счётчик read_failures: при 30 подряд → аварийный выход
  │
  ├── 2. ПОДГОТОВКА КАДРА (_prepare_frame)
  │     cv2.flip(raw_frame, 1)               — зеркальное отражение
  │     Определение cam_aspect vs win_aspect
  │     Ресайз с сохранением пропорций → размещение на canvas
  │     Сохранение cam_frame_w, cam_frame_h, cam_offset_x, cam_offset_y
  │     Возвращает: (canvas, cam_resized)
  │
  ├── 3. ОБНАРУЖЕНИЕ ЛИЦА
  │     cv2.cvtColor(cam_resized → RGB)
  │     face_detector.detect(rgb) → landmarks или None
  │
  ├── 4. ЕСЛИ picture_test И img_read → копирование pic_frame_orig
  │
  ├── 5. ЕСЛИ ЛИЦО ОБНАРУЖЕНО (landmarks != None):
  │     │
  │     ├── _draw_landmarks()              — отрисовка точек глаз и носа
  │     │
  │     ├── if NOT calibrator.is_done:
  │     │     └── calibrator.draw_ui(frame) — точки + инструкции
  │     │
  │     └── else (КАЛИБРОВКА ПРОЙДЕНА):
  │           ├── blink_detector.update() → отображение "Blinks: N"
  │           ├── Отрисовка точки калибровки носа
  │           ├── gaze_calc.calculate() → GazeResult
  │           ├── Определение цвета зоны (зелёный / красный при фиксации)
  │           ├── cv2.circle() + cv2.putText() — зона взгляда на frame/pic_frame
  │           ├── fixation_detector.update() → FixationRecord?
  │           │     └── session.add_fixation_record()
  │           ├── _draw_gaze_direction() — указатель за экраном
  │           └── session.add_gaze_record(GazeRecord(...))
  │
  ├── 6. ОБРАБОТКА КЛАВИШ (_handle_key)
  │     cv2.waitKey(1) → key
  │     'q' → should_quit = True
  │     ' ' → calibrator.process_space_press() [если не откалибровано]
  │     'k' → calibrator.reset() + gaze_calc.reset()
  │     't' → _start_test("Test_", SquareTest, TESTING_SQUARE)
  │     'i' → _start_test("TestX_", CrossTest, TESTING_CROSS)
  │     'u' → _start_test("TestM_", MovingTest, TESTING_MOVING)
  │
  ├── 7. ТЕСТИРОВАНИЕ
  │     if active_test:
  │       active_test.update(frame, elapsed) → finished?
  │       if finished: _finish_test() → should_quit = True
  │
  ├── 8. РЕЖИМ ИЗОБРАЖЕНИЯ (_handle_picture_mode)
  │     if picture_test AND calibrated AND NOT testing:
  │       Первый вызов: countdown → Session() → cv2.imread → pic_frame
  │       Каждый кадр: таймер обратного отсчёта
  │       По истечении duration: session.flush() → should_quit = True
  │
  ├── 9. ПРОВЕРКА ВЫХОДА
  │     if should_quit → break
  │
  └── 10. ОТОБРАЖЕНИЕ
        if picture_test and pic_frame: cv2.imshow(pic_frame)
        else: cv2.imshow(frame)

После выхода из цикла:
  session.flush()          — запись всех буферизованных данных
  camera.release()         — освобождение камеры
  face_detector.close()    — освобождение FaceMesh
```

### 8.4. Модель выполнения (главный поток)

На macOS OpenCV требует, чтобы все GUI-операции (`namedWindow`, `imshow`, `waitKey`) вызывались из **главного потока** процесса. Поэтому `TrackerEngine.start()` выполняется непосредственно в главном потоке:

1. `_start_tracker(config)` сохраняет движок в `_pending_engine` и вызывает `root.quit()` — это **приостанавливает** tkinter mainloop (не уничтожая окна).
2. Цикл `while True` в `main()` получает управление и вызывает `run_pending_engine()`.
3. `engine.start()` выполняется **блокирующе** в главном потоке — OpenCV окна работают корректно.
4. После завершения трекера `root.after(0, ...)` планирует обработку результатов, и `root.mainloop()` запускается снова.

`request_stop()` по-прежнему использует `threading.Event` — для возможного вызова из других мест (например, при закрытии приложения во время работы трекера).

---

## 9. GUI-слой (`views/`)

### 9.1. Базовый класс (`BaseWindow`)

Статические методы, используемые всеми окнами:

| Метод | Назначение |
|-------|-----------|
| `center_window(window, w, h, y_offset)` | Центрирование окна на экране |
| `create_separator(parent)` | Горизонтальная линия-разделитель (Canvas) |
| `create_labeled_combobox(parent, label, values, default, ...)` | Комбобокс с подписью |

### 9.2. Окна приложения

| Класс | Файл | Описание |
|-------|------|----------|
| `MainMenuWindow` | `main_menu.py` | Главное меню: иконка, 3 кнопки + выход. Принимает callback-и `on_test_tracker`, `on_apply_tracker`, `on_charts`, `on_exit` |
| `TrackerConfigWindow` | `tracker_config.py` | Конфигурация запуска: камера, разрешение, фиксации, моргания, DirectShow, время, MA/EXP, графики. Создаёт `TrackerConfig` и вызывает `on_start(config)` |
| `FileSelectionWindow` | `file_selection.py` | Выбор папки и изображения. Валидация путей. Вызывает `on_forward()` при успешном выборе |
| `ChartsConfigWindow` | `charts_config.py` | Выбор папки испытания, тип графика (radio), настройки. Динамическое обновление UI через `_update_ui()` |
| `HelpWindow` | `help_window.py` | Справка: прокручиваемое `Text`-поле с разделами, тегами форматирования, горячими клавишами и описанием файлов результатов |

### 9.3. Навигация между окнами

Паттерн **withdraw/deiconify** сохраняется полностью:

```
MainMenuWindow ──[Испытать]──► TrackerConfigWindow
               ──[Применить]──► FileSelectionWindow ──[Далее]──► TrackerConfigWindow
               ──[Графики]──► ChartsConfigWindow
               ──[Завершить]──► root.destroy()

TrackerConfigWindow ──[Назад]──► root.deiconify() (главное меню)
                    ──[Запустить]──► root.quit() → TrackerEngine в главном потоке

FileSelectionWindow ──[Назад]──► root.deiconify()

ChartsConfigWindow ──[Назад]──► root.deiconify()
```

### 9.4. AppController (координатор)

Класс `AppController` в `main.py` — тонкий координатор (~270 строк), который:
1. Создаёт корневое окно и устанавливает иконку
2. Управляет навигацией между окнами через callback-и
3. Сохраняет `TrackerEngine` в `_pending_engine` и вызывает `root.quit()` для передачи управления в `main()`
4. Метод `run_pending_engine()` запускает `engine.start()` блокирующе в главном потоке, затем планирует обработку результатов через `root.after(0, ...)`
5. Вызывает построение графиков по результатам трекера (из `root.after`, то есть уже внутри mainloop)
6. Делегирует построение графиков из окна `ChartsConfigWindow`

Не содержит UI-логики (вся отрисовка — в классах `*Window`).

---

## 10. Визуализации (`charts/`)

### 10.1. Общая логика (`base_chart.py`)

Функции, устраняющие дублирование между всеми графиками:

| Функция | Назначение |
|---------|-----------|
| `get_folder_number(path)` | Извлечение номера из `gazeTracktionN` (regex) |
| `load_gaze_data_picture(path)` | Загрузка gaze-файла (формат 5 полей) |
| `load_gaze_data_testing(path)` | Загрузка gaze-файла тестирования (6 или 7 полей) |
| `load_gaze_data_moving(path)` | Загрузка gaze-файла движущегося теста (7 полей) |
| `load_fixation_data(path)` | Загрузка fix-файла |
| `draw_fixations(ax, df_fix, width, height)` | **Общая** отрисовка фиксаций: Circle с градиентом cyan→darkblue, нормализация длительности, легенда-градиент |
| `save_and_show(savename)` | Сохранение JPEG (`quality=CHART_JPEG_QUALITY`) + plt.show() |

В оригинале код `draw_fixations` (Circle + colormap + gradient + legend) был **скопирован 3 раза** в трёх разных методах. Теперь это **одна функция**.

### 10.2. Диаграмма рассеивания (`ScatterPlotChart`)

| Метод | Назначение |
|-------|-----------|
| `plot_pictures(...)` | Scatter по изображению: фон + красные точки + фиксации |
| `plot_testing(...)` | Scatter по статическому тестированию: белый фон, синие цели, метрики accuracy/RMS/distance |
| `plot_testing_moving(...)` | Scatter по динамическому тестированию: зелёные цели (старт/финиш), метрики, опциональная тепловая карта |

### 10.3. Тепловая карта (`HeatmapChart`)

`plot(...)` — gaussian KDE → сетка 100×100 → gaussian_filter → custom colormap (blue→cyan→green→yellow→red→darkred). Поддерживает как режим с фоновым изображением, так и режим с белым фоном и синими целями (тестирование).

### 10.4. Гистограмма (`HistogramChart`)

`plot(...)` — 30 бинов по третьему полю (radius), нормализованная гистограмма.

---

## 11. Утилиты (`utils/`)

### 11.1. Логгер (`logger.py`)

**Одна функция** `log(message, level, source)` заменяет три идентичных метода `log()` из оригинальных `app.py`, `tracker.py`, `charts.py`. Использует colorama для цветного вывода.

### 11.2. Файловый I/O (`file_io.py`)

| Функция | Назначение |
|---------|-----------|
| `ensure_directory(path)` | `os.makedirs(path, exist_ok=True)` |
| `get_folder_number(path)` | Извлечение номера из имени папки |
| `write_gaze_records(path, records)` | Запись всех GazeRecord одним блоком |
| `write_fixation_records(path, records)` | Запись всех FixationRecord одним блоком |
| `write_resolution_file(path, w, h)` | Запись `(w,h)` в res.txt |
| `read_resolution_file(path)` | Чтение res.txt → `(w, h)` или `None` |

### 11.3. Платформенные утилиты (`platform_utils.py`)

| Функция | Назначение |
|---------|-----------|
| `get_icon_ico_path()` | Путь к ICO (с поддержкой PyInstaller) |
| `get_icon_png_path()` | Путь к PNG |
| `get_dshow_flag()` | `cv2.CAP_DSHOW` на Windows, `None` на других ОС |
| `default_dshow_enabled()` | `True` на Windows, `False` на macOS/Linux |
| `dshow_available()` | `True` только на Windows |

---

## 12. Формат данных (полная совместимость с v1.0)

Текстовые выходные файлы идентичны оригиналу. Изображения сохраняются в JPEG (меньший размер, незначительная потеря качества):

| Файл | Формат строки / формат | Описание |
|------|------------------------|----------|
| `gazeN.txt` (picture) | `x,y,radius,timestamp,time` | Координаты взгляда |
| `gazeN.txt` (static test) | `x,y,radius,target_x,target_y,timestamp,time` | + координаты цели |
| `gazeN.txt` (moving test) | `x,y,radius,target_x,target_y,timestamp,time` | + координаты цели |
| `fixN.txt` | `mean_x,mean_y,radius,duration,variance,std_dev` | Фиксации |
| `res.txt` | `(width,height)` | Разрешение окна трекера |
| `image.jpg` | JPEG, quality=92 | Копия изображения, ресайзнутая под окно |
| `scatter_plotN.jpg` | JPEG, quality=95, 2400×1350 px | Диаграмма рассеивания |
| `heatmapN.jpg` | JPEG, quality=95, 2400×1350 px | Тепловая карта взгляда |

Имена папок: `gazeTracktionN`, `Test_gazeTracktionN`, `TestX_gazeTracktionN`, `TestM_gazeTracktionN` — без изменений (включая оригинальное написание `Tracktion`).

---

## 13. Полный стек вызовов для основного сценария

Пользователь выбирает изображение, проходит калибровку, смотрит на него, получает графики:

```
main()
  └── tk.Tk() → AppController(root)
        └── _show_main_menu()
              │
              ▼ [Кнопка "Применить трекер"]
              _on_apply_tracker()
                └── FileSelectionWindow(...)
                      ├── choose_folder()     # filedialog
                      ├── choose_file()       # filedialog
                      └── _check_and_forward()
                            │ picture_test = True
                            ▼
                            _show_tracker_config()
                              └── TrackerConfigWindow(...)
                                    │
                                    ▼ [Кнопка "Запустить трекер"]
                                    _start()
                                      └── on_start(TrackerConfig)
                                            │
                                            ▼ AppController._start_tracker()
                                            TrackerEngine(config) → _pending_engine
                                            root.quit()   # приостанавливает mainloop
                                            │
                                            ▼ main() while-loop: run_pending_engine()
                                            engine.start()   [в главном потоке — OpenCV OK]
                                            │
                                            ├── camera.open()           # Подключение камеры
                                            ├── [Покадровый цикл]
                                            │     ├── camera.read_frame()
                                            │     ├── _prepare_frame()        # flip → resize → canvas
                                            │     ├── face_detector.detect()  # FaceMesh
                                            │     ├── calibrator.draw_ui() / calibrator.process_space_press()
                                            │     ├── gaze_calc.calculate()   # → GazeResult
                                            │     ├── blink_detector.update()
                                            │     ├── fixation_detector.update() → FixationRecord?
                                            │     │     └── session.add_fixation_record()
                                            │     ├── session.add_gaze_record()  # → список в памяти
                                            │     ├── _handle_picture_mode()
                                            │     │     ├── _countdown()          # 3-2-1
                                            │     │     ├── Session()             # создание папки
                                            │     │     ├── cv2.imread()          # загрузка изображения
                                            │     │     └── [таймер → session.flush()]  # ОДНА запись
                                            │     └── cv2.imshow()
                                            │
                                            ├── session.flush()           # Все данные → на диск
                                            ├── camera.release()
                                            └── face_detector.close()
                                            │
                                            ▼ run_pending_engine(): engine.get_result() → SessionResult
                                            root.after(0, handle_tracker_result)
                                            root.mainloop()   # возобновляется
                                            │
                                            ▼ [внутри mainloop: _handle_tracker_result()]
                                            │
                                            ├── ScatterPlotChart.plot_pictures(...)
                                            │     ├── load_gaze_data_picture()
                                            │     ├── cv2.imread(image.jpg)
                                            │     ├── plt.scatter()
                                            │     ├── draw_fixations()        # Общий код
                                            │     └── save_and_show()  → scatter_plotN.jpg
                                            │
                                            └── HeatmapChart.plot(...)
                                                  ├── gaussian_kde() → gaussian_filter()
                                                  ├── plt.imshow(heatmap)
                                                  └── save_and_show()  → heatmapN.jpg
```

---

## 14. Полная карта модулей

### `src/config.py` (174 строки)

Все именованные константы приложения.

### `src/main.py` — `AppController` + `main()` (~270 строк)

| Метод | Назначение |
|-------|-----------|
| `__init__(root)` | Инициализация: иконка, пути, создание tests/, показ меню |
| `_show_main_menu()` | Показ главного меню |
| `_on_test_tracker()` | Обработка "Испытать трекер" |
| `_on_apply_tracker()` | Обработка "Применить трекер" → FileSelectionWindow |
| `_on_file_selected()` | Файл выбран → TrackerConfigWindow (picture_test=True) |
| `_on_charts()` | Обработка "Графики" → ChartsConfigWindow |
| `_show_tracker_config()` | Создание и показ TrackerConfigWindow |
| `_start_tracker(config)` | Создание TrackerEngine, сохранение в `_pending_engine`, вызов `root.quit()` |
| `run_pending_engine()` | Запускает `engine.start()` в главном потоке; планирует обработку результатов через `root.after(0, ...)` |
| `_handle_tracker_result(result)` | Построение графиков по результатам трекера (вызывается внутри mainloop) |
| `_build_chart(params)` | Построение графика из ChartsConfigWindow |
| `_back_to_main()` | root.deiconify() — возврат на главный экран |
| `_close_application()` | request_stop() + root.destroy() |
| `main()` | `while True: root.mainloop() → run_pending_engine()` |

### `src/core/camera.py` — `CameraManager` (110 строк)

| Метод | Строки | Назначение |
|-------|--------|-----------|
| `show_loader` | 26–43 | Экран загрузки |
| `open` | 45–78 | Подключение камеры с таймаутом |
| `read_frame` | 80–83 | Чтение одного кадра |
| `release` | 85–89 | Освобождение ресурсов |
| `get_supported_resolutions` | 91–110 | Статический метод: сканирование разрешений |

### `src/core/face_detector.py` — `FaceDetector` (27 строк)

| Метод | Назначение |
|-------|-----------|
| `detect(rgb_frame)` | FaceMesh.process() → landmarks или None |
| `close()` | Освобождение FaceMesh |

### `src/core/calibration.py` — `Calibrator` (148 строк)

| Метод | Назначение |
|-------|-----------|
| `process_space_press(...)` | Обработка пробела: фиксация координат текущей стадии |
| `draw_ui(frame)` | Отрисовка калибровочных точек и инструкций |
| `reset()` | Полный сброс калибровки |
| `is_done` | Property: калибровка завершена? |
| `_get_pupil_midpoint(l, r)` | Статический: среднее двух зрачков |

### `src/core/gaze_calculator.py` — `GazeCalculator` (115 строк)

| Метод | Назначение |
|-------|-----------|
| `calculate(l_eye, r_eye, lt_x, lt_y, rb_x, rb_y)` | Интерполяция → MA → EXP → радиус → GazeResult |
| `reset()` | Очистка сглаживающих буферов |

### `src/core/blink_detector.py` — `BlinkDetector` (47 строк)

| Метод | Назначение |
|-------|-----------|
| `update(left_eye_lm, right_eye_lm)` | EAR → логика морганий → счётчик |
| `_calculate_ear(eye_landmarks)` | Формула EAR для одного глаза |
| `reset()` | Сброс счётчиков |

### `src/core/fixation_detector.py` — `FixationDetector` (86 строк)

| Метод | Назначение |
|-------|-----------|
| `update(gaze_x, gaze_y, screen_w, screen_h)` | Обнаружение фиксации → FixationRecord или None |
| `is_fixating` | Property: идёт ли длительная фиксация |
| `reset()` | Сброс текущей фиксации |
| `_finalize_fixation(duration)` | Вычисление метрик завершённой фиксации |

### `src/core/tracker_engine.py` — `TrackerEngine` (575 строк)

| Метод | Назначение |
|-------|-----------|
| `start()` | Главный покадровый цикл (блокирует поток) |
| `request_stop()` | Потокобезопасная остановка (threading.Event) |
| `get_result()` | Возврат SessionResult после завершения |
| `_prepare_frame(raw)` | flip → resize → canvas + сохранение offset-ов |
| `_draw_landmarks(landmarks, frame)` | Отрисовка точек глаз и носа |
| `_draw_gaze_direction(frame, x, y)` | Указатель за экраном |
| `_handle_key(key, landmarks, w, h)` | Обработка клавиш (q/пробел/k/t/i/u) |
| `_start_test(prefix, cls, state)` | Инициализация тестирования |
| `_finish_test()` | Завершение теста + flush() |
| `_handle_picture_mode(frame)` | Управление режимом изображения |
| `_countdown(frame)` | Обратный отсчёт 3-2-1 |

### `src/core/testing/` (4 файла, ~120 строк суммарно)

| Класс | Файл | Позиции целей |
|-------|------|---------------|
| `BaseTest` | `base_test.py` | ABC: `update()`, `get_current_target()`, `_draw_target()` |
| `SquareTest` | `square_test.py` | 4 позиции × 3 сек |
| `CrossTest` | `cross_test.py` | 8 позиций × 3 сек |
| `MovingTest` | `moving_test.py` | Линейная интерполяция × 5 сек |

### `src/models/` (3 файла, ~170 строк суммарно)

| Класс/Enum | Файл | Назначение |
|------------|------|-----------|
| `TrackerState` | `state.py` | 9 состояний трекера |
| `CalibrationStage` | `state.py` | 4 стадии калибровки + метод `next()` |
| `GazeRecord` | `gaze_data.py` | Dataclass записи взгляда |
| `FixationRecord` | `gaze_data.py` | Dataclass фиксации |
| `GazeResult` | `gaze_data.py` | Результат расчёта взгляда на кадре |
| `Session` | `session.py` | Буферизация + создание папок + flush() |

### `src/views/` (6 файлов, ~580 строк суммарно)

| Класс | Файл | Строк | Назначение |
|-------|------|-------|-----------|
| `BaseWindow` | `base_window.py` | 40 | Утилиты: центрирование, разделители |
| `MainMenuWindow` | `main_menu.py` | 60 | Иконка + 3 кнопки + выход |
| `TrackerConfigWindow` | `tracker_config.py` | 371 | Камера, разрешение, чекбоксы, MA/EXP, графики |
| `FileSelectionWindow` | `file_selection.py` | 85 | Выбор папки + изображения + валидация |
| `ChartsConfigWindow` | `charts_config.py` | 195 | Тип графика, настройки, динамический UI |
| `HelpWindow` | `help_window.py` | ~165 | Прокручиваемая справка с форматированием через теги `Text`-виджета |

### `src/charts/` (4 файла, ~420 строк суммарно)

| Класс/Функция | Файл | Назначение |
|----------------|------|-----------|
| `get_folder_number()` | `base_chart.py` | Извлечение номера из пути |
| `load_gaze_data_*()` | `base_chart.py` | 3 функции загрузки для разных форматов |
| `load_fixation_data()` | `base_chart.py` | Загрузка фиксаций |
| `draw_fixations()` | `base_chart.py` | **Общая** отрисовка фиксаций (устранение тройного дублирования) |
| `save_and_show()` | `base_chart.py` | Сохранение JPEG (`quality=CHART_JPEG_QUALITY`) + показ |
| `ScatterPlotChart` | `scatter_plot.py` | 3 статических метода: pictures, testing, testing_moving |
| `HeatmapChart` | `heatmap.py` | gaussian KDE + custom colormap |
| `HistogramChart` | `histogram.py` | Гистограмма радиусов (30 бинов) |

### `src/utils/` (3 файла, ~85 строк суммарно)

| Модуль | Назначение |
|--------|-----------|
| `logger.py` | Одна функция `log()` — замена трёх дублированных |
| `file_io.py` | Чтение/запись данных (gaze, fixation, resolution) |
| `platform_utils.py` | Определение ОС, пути к иконкам, DirectShow |

---

## 15. Запуск приложения

```bash
# Из корня проекта:
python src/main.py
```

Требования: Python 3.12.x, все зависимости из `requirements.txt`.

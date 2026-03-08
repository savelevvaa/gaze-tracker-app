<div align="center">
<p>
    <img width="100" src="https://github.com/savelevvaa/gaze-tracker-app/blob/master/assets/icon.png">
</p>
<h1>Gaze Tracker Application</h1>
<p><strong>Ветка новой архитектуры — v2.0</strong></p>
</div>
<div align="center">
<p>Функциональное десктопное приложение для сбора данных движения взгляда пользователя при изучении графических изображений</p>

<img src="https://img.shields.io/pypi/pyversions/mediapipe" alt="Python version">  ![GitHub Downloads (all assets, all releases)](https://img.shields.io/github/downloads/savelevvaa/gaze-tracker-app/total)  ![GitHub Issues or Pull Requests](https://img.shields.io/github/issues-closed/savelevvaa/gaze-tracker-app)  ![GitHub Issues or Pull Requests](https://img.shields.io/github/issues-pr-closed/savelevvaa/gaze-tracker-app)

</div>

> **Внимание:** вы находитесь на ветке `new-arch`.
> Здесь хранится переработанная версия приложения с модульной архитектурой (v2.0).
> Стабильная рабочая версия на старой архитектуре доступна в ветке [`master`](https://github.com/savelevvaa/gaze-tracker-app/tree/master).

## 🎯 Описание

Gaze Tracker App — инструмент для отслеживания и анализа движений глаз пользователя. Версия v2.0 полностью сохраняет функциональность и визуальное поведение оригинала, но переписана на чистой слоёной архитектуре: 35 модулей в 6 пакетах вместо 3 монолитных файлов.

Подробнее об архитектуре:
- [Манифест рефакторинга](docs/MANIFEST.md) — цели, структура, описание всех модулей
- [Профайлинг новой архитектуры](docs/PROFILING.md) — детальный разбор алгоритмов, потоков, форматов данных

## 🌟 Возможности
- 🔍 **Отслеживание взгляда в реальном времени**
- 📊 **Визуализация данных с графиками**
- 🖥️ **Тривиальный интерфейс**
- 💾 **Запись данных сеансов испытаний**
- ⚡ **Высокая производительность**
- 🧩 **Модульная архитектура** — каждый компонент изолирован и легко расширяем

## 🛠 Установка
1. Клонируйте репозиторий и переключитесь на ветку `new-arch`:
   ```sh
   git clone https://github.com/savelevvaa/gaze-tracker-app.git
   cd gaze-tracker-app
   git checkout new-arch
   ```
2. Создайте и активируйте виртуальное окружение:
   ```sh
   python -m venv venv
   source venv/bin/activate  # Для Windows: venv\Scripts\activate
   ```
3. Установите зависимости:
   ```sh
   pip install -r requirements.txt
   ```

## 🚀 Запуск приложения
```sh
python src/main.py
```

## 📁 Структура проекта
```
gaze-tracker-app/
├── src/
│   ├── main.py          # Точка входа (AppController)
│   ├── config.py        # Все константы и настройки
│   ├── core/            # Бизнес-логика трекера
│   │   ├── camera.py
│   │   ├── face_detector.py
│   │   ├── calibration.py
│   │   ├── gaze_calculator.py
│   │   ├── blink_detector.py
│   │   ├── fixation_detector.py
│   │   ├── tracker_engine.py
│   │   └── testing/     # Режимы тестирования (square / cross / moving)
│   ├── models/          # Модели данных (dataclass, enum)
│   ├── views/           # GUI-окна (tkinter)
│   ├── charts/          # Визуализации (matplotlib)
│   └── utils/           # Логгер, файловый I/O, платформенные утилиты
├── assets/              # Ресурсы (иконки)
├── docs/
│   ├── MANIFEST.md      # Манифест рефакторинга
│   └── PROFILING.md     # Профайлинг новой архитектуры
└── requirements.txt
```

## 🤝 Вклад в проект
Буду рад новым идеям и предложениям! Открывайте issues и отправляйте pull requests.

## 📬 Контакты
По вопросам пишите на [savelevvaa@mail.ru](mailto:savelevvaa@mail.ru) или создавайте issue.

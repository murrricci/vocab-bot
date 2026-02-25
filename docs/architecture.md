# Архитектура Vocab Bot

## Обзор

Vocab Bot — Telegram-бот с архитектурой на основе aiogram v3 (long polling), PostgreSQL для хранения данных, APScheduler для планирования и OpenRouter API для генерации контента через LLM.

## Компоненты

```
┌─────────────────────────────────────────────────┐
│                 Telegram Bot                     │
│                (aiogram v3)                      │
└────────┬──────────────────────────┬──────────────┘
         │                          │
    ┌────▼─────┐           ┌────────▼───────────┐
    │ Handlers │           │    Scheduler        │
    │ /start   │           │  (APScheduler)      │
    │ /addwords│           │  Ежедневные задания │
    │ /quiz    │           └────────┬────────────┘
    │ /settime │                    │
    └────┬─────┘                    ▼
         │                 ┌────────────────────┐
         ▼                 │   Quiz Engine       │
    ┌──────────────┐       │  send_quiz          │
    │  LLM Service │◄──────┤  send_fill_blank    │
    │  (OpenRouter) │       │  check_fill_answer  │
    └──────────────┘       └────────┬────────────┘
                                    │
                           ┌────────▼────────────┐
                           │   PostgreSQL DB      │
                           │   (via SQLAlchemy)   │
                           └─────────────────────┘
```

## Структура проекта

```
vocab-bot/
├── src/
│   ├── bot/
│   │   ├── handlers/        # Обработчики команд Telegram
│   │   │   ├── start.py     # /start, /help, /guide, выбор роли
│   │   │   ├── teacher.py   # /addwords, /addstudent, /settime, /quiz, /stats
│   │   │   └── quiz.py      # Обработка ответов (poll + текст)
│   │   ├── middlewares/
│   │   │   └── db.py        # Middleware для AsyncSession
│   │   └── keyboards/
│   │       └── common.py    # Inline-клавиатуры
│   ├── db/
│   │   ├── models.py        # SQLAlchemy модели
│   │   ├── database.py      # Engine и session factory
│   │   └── repositories/    # Репозитории (CRUD)
│   │       ├── user_repo.py
│   │       ├── word_repo.py
│   │       └── quiz_repo.py
│   ├── services/
│   │   ├── quiz_engine.py   # Генерация и проверка заданий
│   │   ├── scheduler.py     # APScheduler — отправка по таймеру
│   │   └── llm.py           # Интеграция с OpenRouter
│   ├── config.py            # Pydantic Settings (из .env)
│   └── main.py              # Точка входа
├── db/migration/            # Flyway SQL миграции
├── api-specifications/      # Спецификации API
├── docs/                    # Документация
├── tests/                   # Тесты
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## Роли пользователей

| Роль | Описание |
|------|----------|
| `teacher` | Учитель — добавляет слова, управляет учениками, отправляет задания |
| `student` | Ученик — получает и отвечает на задания |
| `both` | Учитель + ученик — для тестирования на себе |

## Типы заданий

### Quiz (квиз)

1. Бот генерирует вопрос: "Как переводится слово 'X'?"
2. 4 варианта ответа (1 правильный, 3 неправильных от LLM или из БД)
3. Отправляется как Telegram Poll (type=quiz)
4. При неправильном ответе и наличии ассоциации — повтор с подсказкой

### Fill (вставь пропущенное слово)

1. LLM генерирует предложение со словом
2. Слово заменяется на `___`
3. Бот отправляет текстовое сообщение с подсказкой-переводом
4. Ученик отвечает текстом
5. Бот проверяет ответ (case-insensitive)
6. При ошибке и наличии ассоциации — повторное задание с подсказкой

## Поток данных

### Добавление слов

```
Учитель → /addwords [@student]
  → word_repo.bulk_create() → таблица words
  → [если @student] word_repo.assign_words_to_student() → таблица student_words
```

### Привязка ученика

```
Учитель → /addstudent @username
  → user_repo.add_student_to_teacher() → таблица teacher_students
  → word_repo.assign_words_to_student() → все слова учителя назначаются ученику
```

### Отправка задания

```
Учитель → /quiz @student [quiz|fill]
  → quiz_repo.get_word_for_quiz() → случайное неотвеченное слово
  → [quiz] send_quiz() → LLM генерирует варианты → Telegram Poll
  → [fill] send_fill_blank() → LLM генерирует предложение → текстовое сообщение
  → quiz_repo.create_session() → сохранение сессии
```

### Планировщик

```
APScheduler (каждую минуту)
  → quiz_repo.get_active_schedules()
  → для каждого расписания: сверяет текущее время с send_time
  → если совпало: отправляет задание (quiz или fill в зависимости от task_type)
```

## Миграции

Используется Flyway (запускается в Docker-контейнере перед стартом бота):

| Версия | Описание |
|--------|----------|
| V1 | Начальная схема: users, teacher_students, words, student_words, quiz_schedules, quiz_sessions |
| V2 | Индексы для оптимизации запросов |
| V3 | Поддержка роли `both` |
| V4 | Колонка `task_type` в quiz_schedules и quiz_sessions |

## Конфигурация

Все настройки через переменные окружения (`.env`):

| Переменная | Описание |
|------------|----------|
| `BOT_TOKEN` | Токен Telegram-бота от @BotFather |
| `OPENROUTER_API_KEY` | API-ключ OpenRouter |
| `LLM_MODEL` | Модель LLM (по умолчанию `google/gemma-3-12b-it:free`) |
| `DATABASE_URL` | Строка подключения PostgreSQL |
| `POSTGRES_DB` | Имя базы данных |
| `POSTGRES_USER` | Пользователь PostgreSQL |
| `POSTGRES_PASSWORD` | Пароль PostgreSQL |

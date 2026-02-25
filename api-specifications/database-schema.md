# Database Schema Specification

PostgreSQL 16. Миграции через Flyway.

## ER-диаграмма

```
users ──────┬──── teacher_students ────┬──── users
  │ (teacher)│                          │ (student)
  │          └─────────────────────────┘
  │
  ├──── words
  │       │
  │       ├──── student_words ──── users (student)
  │       │
  │       └──── quiz_sessions ──── users (student)
  │
  └──── quiz_schedules ──── users (student)
```

## Таблицы

### users

Пользователи бота (учителя и ученики).

| Колонка | Тип | Nullable | Default | Описание |
|---------|-----|:---:|---------|----------|
| `id` | BIGINT | PK | — | Telegram user ID |
| `role` | VARCHAR(10) | NOT NULL | — | `teacher`, `student`, `both` |
| `name` | VARCHAR(255) | NOT NULL | — | Имя пользователя |
| `username` | VARCHAR(255) | NULL | — | Telegram @username |
| `timezone` | VARCHAR(50) | NOT NULL | `UTC` | Часовой пояс |
| `created_at` | TIMESTAMP | NOT NULL | `NOW()` | Дата регистрации |

**Constraints**: `CHECK (role IN ('teacher', 'student', 'both'))`

### teacher_students

Связь учитель-ученик (M:N).

| Колонка | Тип | Nullable | Default | Описание |
|---------|-----|:---:|---------|----------|
| `teacher_id` | BIGINT | PK, FK → users | — | ID учителя |
| `student_id` | BIGINT | PK, FK → users | — | ID ученика |
| `created_at` | TIMESTAMP | NOT NULL | `NOW()` | Дата привязки |

### words

Словарные слова учителя.

| Колонка | Тип | Nullable | Default | Описание |
|---------|-----|:---:|---------|----------|
| `id` | SERIAL | PK | auto | — |
| `teacher_id` | BIGINT | FK → users, NOT NULL | — | Кто добавил |
| `word` | VARCHAR(255) | NOT NULL | — | Слово на английском |
| `translation` | VARCHAR(255) | NOT NULL | — | Перевод на русский |
| `association` | TEXT | NULL | — | Мнемоническая ассоциация |
| `created_at` | TIMESTAMP | NOT NULL | `NOW()` | — |

### student_words

Назначение слов конкретным ученикам.

| Колонка | Тип | Nullable | Default | Описание |
|---------|-----|:---:|---------|----------|
| `id` | SERIAL | PK | auto | — |
| `student_id` | BIGINT | FK → users, NOT NULL | — | ID ученика |
| `word_id` | INT | FK → words, NOT NULL | — | ID слова |
| `assigned_at` | TIMESTAMP | NOT NULL | `NOW()` | — |

**Constraints**: `UNIQUE (student_id, word_id)`

### quiz_schedules

Расписание ежедневных заданий.

| Колонка | Тип | Nullable | Default | Описание |
|---------|-----|:---:|---------|----------|
| `id` | SERIAL | PK | auto | — |
| `student_id` | BIGINT | FK → users, UNIQUE, NOT NULL | — | ID ученика |
| `send_time` | TIME | NOT NULL | `09:00` | Время отправки |
| `timezone` | VARCHAR(50) | NOT NULL | `UTC` | Часовой пояс |
| `active` | BOOLEAN | NOT NULL | `TRUE` | Активно ли расписание |
| `task_type` | VARCHAR(10) | NOT NULL | `quiz` | Тип задания: `quiz` или `fill` |
| `updated_at` | TIMESTAMP | NOT NULL | `NOW()` | — |

### quiz_sessions

История отправленных заданий и ответов.

| Колонка | Тип | Nullable | Default | Описание |
|---------|-----|:---:|---------|----------|
| `id` | SERIAL | PK | auto | — |
| `student_id` | BIGINT | FK → users, NOT NULL | — | ID ученика |
| `word_id` | INT | FK → words, NOT NULL | — | ID слова |
| `telegram_message_id` | INT | NULL | — | ID сообщения в Telegram |
| `sent_at` | TIMESTAMP | NOT NULL | `NOW()` | Время отправки |
| `answered_at` | TIMESTAMP | NULL | — | Время ответа |
| `is_correct` | BOOLEAN | NULL | — | Правильный ли ответ |
| `attempt` | SMALLINT | NOT NULL | `1` | Номер попытки |
| `hint_sent` | BOOLEAN | NOT NULL | `FALSE` | Была ли отправлена подсказка |
| `task_type` | VARCHAR(10) | NOT NULL | `quiz` | Тип задания: `quiz` или `fill` |

## Индексы

```sql
-- teacher_students
idx_teacher_students_student_id ON teacher_students (student_id)
idx_teacher_students_teacher_id ON teacher_students (teacher_id)

-- words
idx_words_teacher_id ON words (teacher_id)

-- student_words
idx_student_words_student_id ON student_words (student_id)
idx_student_words_word_id ON student_words (word_id)

-- quiz_sessions
idx_quiz_sessions_student_id ON quiz_sessions (student_id)
idx_quiz_sessions_word_id ON quiz_sessions (word_id)
idx_quiz_sessions_student_sent_at ON quiz_sessions (student_id, sent_at DESC)
idx_quiz_sessions_student_unanswered ON quiz_sessions (student_id) WHERE answered_at IS NULL
idx_quiz_sessions_telegram_msg_id ON quiz_sessions (telegram_message_id) WHERE telegram_message_id IS NOT NULL
```

## Миграции (Flyway)

| Файл | Описание |
|------|----------|
| `V1__init_schema.sql` | Начальная схема всех таблиц |
| `V2__add_indexes.sql` | Индексы |
| `V3__role_both.sql` | Добавление роли `both` в CHECK constraint |
| `V4__task_type.sql` | Колонка `task_type` в quiz_schedules и quiz_sessions |

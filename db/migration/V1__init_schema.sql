CREATE TABLE users (
    id         BIGINT       PRIMARY KEY,
    role       VARCHAR(10)  NOT NULL CHECK (role IN ('teacher', 'student')),
    name       VARCHAR(255) NOT NULL,
    username   VARCHAR(255),
    timezone   VARCHAR(50)  NOT NULL DEFAULT 'UTC',
    created_at TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE TABLE teacher_students (
    teacher_id BIGINT    NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    student_id BIGINT    NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (teacher_id, student_id)
);

CREATE TABLE words (
    id          SERIAL       PRIMARY KEY,
    teacher_id  BIGINT       NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    word        VARCHAR(255) NOT NULL,
    translation VARCHAR(255) NOT NULL,
    association TEXT,
    created_at  TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE TABLE student_words (
    id          SERIAL    PRIMARY KEY,
    student_id  BIGINT    NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    word_id     INT       NOT NULL REFERENCES words (id) ON DELETE CASCADE,
    assigned_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE (student_id, word_id)
);

CREATE TABLE quiz_schedules (
    id         SERIAL      PRIMARY KEY,
    student_id BIGINT      NOT NULL UNIQUE REFERENCES users (id) ON DELETE CASCADE,
    send_time  TIME        NOT NULL DEFAULT '09:00',
    timezone   VARCHAR(50) NOT NULL DEFAULT 'UTC',
    active     BOOLEAN     NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMP   NOT NULL DEFAULT NOW()
);

CREATE TABLE quiz_sessions (
    id                  SERIAL    PRIMARY KEY,
    student_id          BIGINT    NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    word_id             INT       NOT NULL REFERENCES words (id) ON DELETE CASCADE,
    telegram_message_id INT,
    sent_at             TIMESTAMP NOT NULL DEFAULT NOW(),
    answered_at         TIMESTAMP,
    is_correct          BOOLEAN,
    attempt             SMALLINT  NOT NULL DEFAULT 1,
    hint_sent           BOOLEAN   NOT NULL DEFAULT FALSE
);

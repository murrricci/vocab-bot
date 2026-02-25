CREATE INDEX idx_teacher_students_student_id ON teacher_students (student_id);
CREATE INDEX idx_teacher_students_teacher_id ON teacher_students (teacher_id);

CREATE INDEX idx_words_teacher_id ON words (teacher_id);

CREATE INDEX idx_student_words_student_id ON student_words (student_id);
CREATE INDEX idx_student_words_word_id     ON student_words (word_id);

CREATE INDEX idx_quiz_sessions_student_id         ON quiz_sessions (student_id);
CREATE INDEX idx_quiz_sessions_word_id            ON quiz_sessions (word_id);
CREATE INDEX idx_quiz_sessions_student_sent_at    ON quiz_sessions (student_id, sent_at DESC);
CREATE INDEX idx_quiz_sessions_student_unanswered ON quiz_sessions (student_id) WHERE answered_at IS NULL;
CREATE INDEX idx_quiz_sessions_telegram_msg_id    ON quiz_sessions (telegram_message_id) WHERE telegram_message_id IS NOT NULL;

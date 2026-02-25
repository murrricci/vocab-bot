ALTER TABLE quiz_schedules ADD COLUMN task_type VARCHAR(10) NOT NULL DEFAULT 'quiz';
ALTER TABLE quiz_sessions ADD COLUMN task_type VARCHAR(10) NOT NULL DEFAULT 'quiz';

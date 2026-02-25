Feature: Setting Quiz Time
  As a teacher
  I want to set a daily quiz schedule for my student
  So that quizzes are sent automatically

  Background:
    Given a registered teacher with telegram_id 700 and name "TeacherT"
    And a registered student with telegram_id 701 and name "StudentT" and username "stud_t"

  @component @settime
  Scenario: Teacher sets quiz time for student
    When the teacher sends "/settime @stud_t 09:00 Europe/Moscow"
    Then the bot should reply with text containing "09:00"
    And the bot should reply with text containing "Europe/Moscow"
    And a quiz schedule should exist for student 701 at "09:00" timezone "Europe/Moscow"

  @component @settime
  Scenario: Teacher sets quiz time with default timezone
    When the teacher sends "/settime 701 14:30"
    Then the bot should reply with text containing "14:30"
    And a quiz schedule should exist for student 701 at "14:30" timezone "UTC"

  @component @settime
  Scenario: Teacher sends settime without arguments
    When the teacher sends "/settime"
    Then the bot should reply with text containing "Формат"

  @component @settime
  Scenario: Teacher sends invalid time format
    When the teacher sends "/settime @stud_t abc"
    Then the bot should reply with text containing "Неверный формат времени"

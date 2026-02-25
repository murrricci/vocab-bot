Feature: Statistics
  As a teacher
  I want to see statistics for my students
  So that I can track their learning progress

  @component @stats
  Scenario: Teacher sees stats for a student with quiz history
    Given a registered teacher with telegram_id 800 and name "TeacherS"
    And a registered student with telegram_id 801 and name "StudentS"
    And student 801 is linked to teacher 800
    And teacher 800 has words:
      | word      | translation  |
      | ephemeral | мимолётный   |
      | resilient | стойкий      |
    And words are assigned to student 801
    And student 801 has completed 2 quizzes with 1 correct
    When the teacher sends "/stats"
    Then the bot should reply with text containing "StudentS"
    And the bot should reply with text containing "Квизов пройдено: 2"
    And the bot should reply with text containing "Правильных: 1"

  @component @stats
  Scenario: Teacher with no students sees appropriate message
    Given a registered teacher with telegram_id 810 and name "TeacherNoStudents"
    When the teacher sends "/stats"
    Then the bot should reply with text containing "нет учеников"

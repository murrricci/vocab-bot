Feature: Adding Student
  As a teacher
  I want to link a student to my account
  So that I can assign words and quizzes to them

  Background:
    Given a registered teacher with telegram_id 600 and name "TeacherA"
    And a registered student with telegram_id 601 and name "StudentA" and username "stud_a"

  @component @addstudent
  Scenario: Teacher links student by username
    When the teacher sends "/addstudent @stud_a"
    Then the bot should reply with text containing "StudentA привязан"
    And student 601 should be linked to teacher 600

  @component @addstudent
  Scenario: Teacher links student by telegram_id
    When the teacher sends "/addstudent 601"
    Then the bot should reply with text containing "StudentA привязан"

  @component @addstudent
  Scenario: Teacher tries to link non-existent student
    When the teacher sends "/addstudent @nobody"
    Then the bot should reply with text containing "Ученик не найден"

  @component @addstudent
  Scenario: Teacher sends addstudent without arguments
    When the teacher sends "/addstudent"
    Then the bot should reply with text containing "Формат"

  @component @addstudent
  Scenario: Student cannot add students
    When user 601 sends "/addstudent @stud_a"
    Then the bot should reply with text containing "только учителям"

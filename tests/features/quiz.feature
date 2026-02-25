Feature: Quiz Generation and Answer Handling
  As a student
  I want to receive vocabulary quizzes
  So that I can learn new words effectively

  @component @quiz
  Scenario: Quiz is generated for a student with assigned words
    Given a registered teacher with telegram_id 900 and name "TeacherQ"
    And a registered student with telegram_id 901 and name "StudentQ"
    And student 901 is linked to teacher 900
    And teacher 900 has words:
      | word      | translation  | association               |
      | ephemeral | мимолётный   | эфир — лёгкий             |
      | resilient | стойкий      |                           |
      | eloquent  | красноречивый|                           |
      | verbose   | многословный |                           |
    And words are assigned to student 901
    When a quiz is sent to student 901
    Then a quiz session should be created for student 901

  @component @quiz
  Scenario: Correct answer is recorded
    Given a registered teacher with telegram_id 910 and name "TeacherQ2"
    And a registered student with telegram_id 911 and name "StudentQ2"
    And student 911 is linked to teacher 910
    And teacher 910 has words:
      | word      | translation  |
      | ephemeral | мимолётный   |
      | resilient | стойкий      |
      | eloquent  | красноречивый|
      | verbose   | многословный |
    And words are assigned to student 911
    And a quiz session exists for student 911 with word "ephemeral"
    When student 911 answers correctly
    Then the quiz session should be marked as correct

  @component @quiz
  Scenario: Wrong answer triggers hint if association exists
    Given a registered teacher with telegram_id 920 and name "TeacherQ3"
    And a registered student with telegram_id 921 and name "StudentQ3"
    And student 921 is linked to teacher 920
    And teacher 920 has words:
      | word      | translation | association          |
      | ephemeral | мимолётный  | эфир — лёгкий        |
      | resilient | стойкий     |                      |
      | eloquent  | красноречивый|                     |
      | verbose   | многословный|                      |
    And words are assigned to student 921
    And a quiz session exists for student 921 with word "ephemeral"
    When student 921 answers incorrectly
    Then the quiz session should be marked as incorrect
    And a hint should be sent for the quiz session

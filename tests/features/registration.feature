Feature: User Registration
  As a Telegram user
  I want to register in Vocab Bot
  So that I can use it as a teacher or student

  @component @registration
  Scenario: New user receives role selection prompt
    Given a new user with telegram_id 100 and name "Alice"
    When the user sends "/start"
    Then the bot should reply with text containing "Выберите вашу роль"

  @component @registration
  Scenario: User registers as teacher
    Given a new user with telegram_id 200 and name "Bob"
    When the user selects role "teacher"
    Then the user should be saved in the database with role "teacher"
    And the bot should confirm registration as "учитель"

  @component @registration
  Scenario: User registers as student
    Given a new user with telegram_id 300 and name "Carol"
    When the user selects role "student"
    Then the user should be saved in the database with role "student"
    And the bot should confirm registration as "ученик"

  @component @registration
  Scenario: Already registered user gets notified
    Given a registered teacher with telegram_id 400 and name "Dave"
    When the user sends "/start"
    Then the bot should reply with text containing "Вы уже зарегистрированы"

Feature: Adding Words
  As a teacher
  I want to add vocabulary words in bulk
  So that my students can learn them through quizzes

  Background:
    Given a registered teacher with telegram_id 500 and name "Teacher1"

  @component @addwords
  Scenario: Teacher adds words with translations
    When the teacher sends "/addwords\nephemeral, мимолётный\nresilient, стойкий"
    Then the bot should reply with text containing "Добавлено слов: 2"
    And 2 words should exist in the database for teacher 500

  @component @addwords
  Scenario: Teacher adds words with optional associations
    When the teacher sends "/addwords\nephemeral, мимолётный, эфир — лёгкий\neloquent, красноречивый"
    Then the bot should reply with text containing "Добавлено слов: 2"
    And the word "ephemeral" should have association "эфир — лёгкий"
    And the word "eloquent" should have no association

  @component @addwords
  Scenario: Teacher sends addwords without words
    When the teacher sends "/addwords"
    Then the bot should reply with text containing "Формат"

  @component @addwords
  Scenario: Teacher sends invalid word format
    When the teacher sends "/addwords\nbadformat"
    Then the bot should reply with text containing "Ошибки"

  @component @addwords
  Scenario: Student cannot add words
    Given a registered student with telegram_id 501 and name "Student1"
    When user 501 sends "/addwords\nword, перевод"
    Then the bot should reply with text containing "только учителям"

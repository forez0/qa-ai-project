# language: en
# Згенеровано скілом bdd-gherkin з вимоги REQ-AUTH-01 (docs/test-design/TD-001-user-registration.md)
@api @auth
Feature: Авторизація користувача через API
  Як користувач QA Demo Shop
  Я хочу входити за логіном і паролем
  Щоб отримати токен доступу до захищених ресурсів

  Background:
    Given the Demo Shop API is running

  @smoke
  Scenario: Успішний вхід з валідними даними
    When I log in as "qa_user" with the seed password
    Then the response status is 200
    And the response contains a token

  Scenario Outline: Відмова у вході з невалідними даними
    When I log in as "<username>" with password "<password>"
    Then the response status is <status>
    And the error message is "<error>"

    Examples:
      | username | password   | status | error                              |
      | qa_user  | wrong-pass | 401    | Invalid username or password       |
      | ghost    | whatever   | 401    | Invalid username or password       |
      | qa_user  |            | 400    | Username and password are required |

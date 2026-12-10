---
name: bdd-gherkin
description: Перетворює текстові вимоги або user story на BDD-сценарії мовою Gherkin для behave (.feature + step definitions). Використовуй, коли просять BDD, Gherkin, сценарії Given/When/Then, feature-файл або behave-тест.
allowed-tools: Read, Grep, Glob, Write, Bash(python -m behave:*)
---

# Skill: Requirements → Gherkin (behave)

## Коли активується
- «Опиши вимогу в Gherkin», «створи feature-файл», «BDD для …», `/gen-test bdd: …`.

## Вхідні дані
- Вимога / user story / acceptance criteria (обов'язково).
- Тип: API чи UI (визначає, які кроки перевикористовувати: `ApiClient` чи Page Objects).
- Опційно: готовий тест-дизайн із `docs/test-design/` — бери з нього `Examples`.

## Послідовність дій
1. Виділи актора, мету, цінність → заголовок `Feature` + narrative.
2. Кожен acceptance criterion → `Scenario`. Однакова структура з різними даними → `Scenario Outline` + `Examples`
   (дані — з EP/BVA/decision table).
3. Спільні передумови → `Background`.
4. Кроки — **декларативні** (бізнес-мова, без локаторів, URL, JSON). Given — стан, When — одна дія, Then — спостережуваний результат.
5. Перевір, які кроки вже існують у `features/steps/` (Grep за текстом) — **перевикористай**, не дублюй.
6. Згенеруй відсутні step definitions у `features/steps/<domain>_steps.py` (параметри через `{name}` / `{n:d}`).
7. Перевір синтаксис: `python -m behave --dry-run features` → потім реальний прогін `python -m behave features`.

## Шаблон результату
```gherkin
@<api|ui> @<REQ-ID>
Feature: <Назва функціональності>
  As a <роль>
  I want <можливість>
  So that <цінність>

  Background:
    Given <спільна передумова>

  @smoke
  Scenario: <позитивний сценарій>
    When <дія>
    Then <результат>

  Scenario Outline: <негативні варіанти>
    When <дія з "<param>">
    Then <результат "<expected>">
    Examples:
      | param | expected |
```

## Антипатерни (не допускати)
- Імперативні кроки «click #login-btn», «send POST /api/login».
- Кілька When в одному сценарії; Then, що перевіряє внутрішній стан, а не видимий результат.
- Залежність сценаріїв один від одного.

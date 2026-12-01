[Главная](../../../README.md) → [C#/.NET](../README.md) → [Тестирование](README.md) → Coverage и mutation testing: практика C#/.NET

# Coverage и mutation testing: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../engineering/testing/07-coverage-and-mutation.md) · [Раздел](README.md)

Контекст существующих примеров: C#/.NET и xUnit **v2**. Типы Order, сервисы и хранилища — код приложения, часто опущенный из фрагментов; они не образуют готовый проект. Версии дополнительных библиотек и реальные интеграции требуют отдельной фиксации. Не смешивай Task-сигнатуры IAsyncLifetime v2 с ValueTask API v3.

## Содержание

- [Test Coverage](#test-coverage)
- [Mutation testing](#mutation-testing)
- [Инструменты](#инструменты)
- [См. также](#см-также)

## Test Coverage

Coverage — процент строк / ветвей кода, которые выполнились хотя бы в одном тесте.


**Проблема с coverage как метрикой:**

```csharp
// Coverage 100% — тест бесполезен
[Fact]
public void Calculate_RunsWithoutException()
{
    var service = new PricingService();
    service.Calculate(new Order()); // выполнили код — покрытие есть
    Assert.True(true, "...");       // не проверяем результат
}
```

Coverage показывает что код выполнился, но не что он работает правильно. Высокое покрытие без значимых assertions может создавать ложное ощущение безопасности.

**Практическая цель**: покрывать риски и граничные условия бизнес-логики; порог покрытия выбирается для проекта.

```bash
# Подключение coverlet
dotnet add package coverlet.collector

# Запуск с покрытием
dotnet test --collect:"XPlat Code Coverage"

# Генерация отчёта
dotnet tool install -g dotnet-reportgenerator-globaltool
reportgenerator -reports:"**/coverage.cobertura.xml" -targetdir:"coverage-report" -reporttypes:Html
```

## Mutation testing

У текущего Stryker.NET runtime инструмента требует .NET 10 или новее; target приложения может оставаться .NET 8. Для воспроизводимого запуска фиксируй версию инструмента в локальном tool manifest. Команды ниже — иллюстрация CLI, не выполненная установка.


Stryker вносит небольшие «мутации» в код (заменяет `>` на `>=`, `+` на `-`) и проверяет, что тесты это обнаруживают. Выжившая мутация может означать пробел в проверках; эквивалентные мутации не меняют наблюдаемое поведение и требуют отдельного анализа.

```bash
dotnet tool install -g dotnet-stryker
dotnet stryker
```

Метрика зависит от правил инструмента. Например, Stryker считает detected = killed + timeout, valid = detected + survived + no coverage, score = detected / valid × 100%; compile/runtime errors и исключённые мутации учитываются иначе. Сравнивать числа нужно с одинаковой областью и настройками.

## Инструменты

```bash
dotnet add package coverlet.collector          # coverage в тестах
dotnet tool install -g dotnet-reportgenerator-globaltool  # HTML-отчёт
dotnet tool install -g dotnet-stryker          # mutation testing
dotnet add package BenchmarkDotNet            # микробенчмарки
dotnet add package NBomber                    # нагрузочные тесты
```

## См. также

- [Unit-тесты в .NET](04-unit-tests.md)
- [Антипаттерны тестирования](09-antipatterns.md)
- [Оглавление раздела](README.md)

---

← [Интеграционные тесты](06-integration-tests.md) · [Оглавление раздела](README.md) · [Устройство xUnit](08-xunit-internals.md) →

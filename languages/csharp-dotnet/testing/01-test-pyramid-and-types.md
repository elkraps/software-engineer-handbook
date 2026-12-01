[Главная](../../../README.md) → [C#/.NET](../README.md) → [Тестирование](README.md) → Пирамида и виды тестов: практика C#/.NET

# Пирамида и виды тестов: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../engineering/testing/01-test-pyramid-and-types.md) · [Раздел](README.md)

Контекст существующих примеров: C#/.NET и xUnit **v2**. Типы Order, сервисы и хранилища — код приложения, часто опущенный из фрагментов; они не образуют готовый проект. Версии дополнительных библиотек и реальные интеграции требуют отдельной фиксации. Не смешивай Task-сигнатуры IAsyncLifetime v2 с ValueTask API v3.

## Содержание

- [Виды тестов](#виды-тестов)

## Виды тестов

```mermaid
mindmap
  root((Виды тестов))
    Unit
      Изолированный
      Без I/O
      In-process
    Integration
      Реальная БД
      Реальный HTTP
      Testcontainers
    E2E
      Playwright
      Selenium
      Полный стек
    Contract
      Pact
      Между сервисами
    Mutation
      Stryker.NET
      Качество тестов
    Performance
      BenchmarkDotNet
      NBomber
```

### Unit-тест

Тестирует одну единицу логики (класс, метод) в полной изоляции. Внешние зависимости изолируются; простые объекты и чистые функции можно использовать напрямую.

```csharp
// Тестируем OrderService.Calculate без реального репозитория
public class OrderServiceTests
{
    [Fact]
    public void Calculate_WithDiscount_AppliesPercentage()
    {
        var service = new OrderService();
        var order = new Order { BasePrice = 100m, DiscountPercent = 10 };

        var result = service.Calculate(order);

        Assert.Equal(90m, result.Total);
    }
}
```

### Integration-тест

Проверяет взаимодействие нескольких компонентов: сервис + репозиторий + реальная БД.

```csharp
// Тест поднимает реальный PostgreSQL через Testcontainers
public class OrderRepositoryTests : IAsyncLifetime
{
    private PostgreSqlContainer _postgres = new PostgreSqlBuilder().Build();

    public async Task InitializeAsync() => await _postgres.StartAsync();
    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    [Fact]
    public async Task Save_ValidOrder_PersistsToDatabase()
    {
        var repo = new OrderRepository(_postgres.GetConnectionString());
        var order = new Order { Id = Guid.NewGuid(), Total = 99.99m };

        await repo.Save(order);
        var found = await repo.Find(order.Id);

        Assert.NotNull(found);
    }
}
```

### E2E-тест

Проверяет пользовательский сценарий через развёрнутую систему. Пример ниже с `WebApplicationFactory` — интеграционный API-тест в памяти; для E2E нужен реальный запуск приложения и его зависимостей.

```csharp
public class CheckoutApiTests : IClassFixture<WebApplicationFactory<Program>>
{
    private readonly HttpClient _client;

    public CheckoutApiTests(WebApplicationFactory<Program> factory)
    {
        _client = factory.CreateClient();
    }

    [Fact]
    public async Task Checkout_ValidCart_Returns201()
    {
        var response = await _client.PostAsJsonAsync("/api/checkout", new
        {
            CartId = "abc-123",
            PaymentToken = "tok_test"
        });

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
    }
}
```

### Contract-тест (Pact)

Потребитель (consumer) описывает контракт: «я ожидаю такой ответ». Провайдер проверяет, что реально отвечает именно так. Особенно важно в микросервисах — позволяет обнаружить несовместимость без запуска всего стека.

### Mutation-тест (Stryker.NET)

Stryker вносит небольшие «мутации» в код (заменяет `>` на `>=`, `+` на `-`) и проверяет, что тесты это обнаруживают. Выжившая мутация может означать пробел в проверках; эквивалентные мутации не меняют наблюдаемое поведение и требуют отдельного анализа.

```bash
dotnet tool install -g dotnet-stryker
dotnet stryker
```

Stryker различает killed, timeout, survived и no coverage; формулу и исключения см. в [главе о метриках](07-coverage-and-mutation.md#mutation-testing).

### Performance-тест

```csharp
[MemoryDiagnoser]
public class SerializerBenchmark
{
    private readonly Order _order = new() { Id = Guid.NewGuid(), Total = 100m };

    [Benchmark]
    public string SystemTextJson() => JsonSerializer.Serialize(_order);

    [Benchmark]
    public string Newtonsoft() => JsonConvert.SerializeObject(_order);
}
```

---

[Оглавление раздела](README.md) · [AAA и FIRST: практика C#/.NET](02-aaa-first.md) →

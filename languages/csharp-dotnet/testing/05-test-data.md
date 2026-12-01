[Главная](../../../README.md) → [C#/.NET](../README.md) → [Тестирование](README.md) → Данные для тестов: практика C#/.NET

# Данные для тестов: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../engineering/testing/05-test-data.md) · [Раздел](README.md)

Контекст существующих примеров: C#/.NET и xUnit **v2**. Типы Order, сервисы и хранилища — код приложения, часто опущенный из фрагментов; они не образуют готовый проект. Версии дополнительных библиотек и реальные интеграции требуют отдельной фиксации. Не смешивай Task-сигнатуры IAsyncLifetime v2 с ValueTask API v3.

## Содержание

- [Test Data Builder](#test-data-builder)
- [Object Mother](#object-mother)
- [Генераторы данных](#генераторы-данных)
- [Ограничения генераторов](#ограничения-генераторов)
- [См. также](#см-также)

## Test Data Builder

Builder решает проблему «хрупких тестов»: когда в конструктор добавляется новое поле — ломаются все тесты, где объект создаётся напрямую.

```csharp
/// <summary>
/// Builds Order test fixtures with sensible defaults.
/// Override only what matters for a specific test.
/// </summary>
public class OrderBuilder
{
    private Guid _id = Guid.NewGuid();
    private decimal _total = 100m;
    private string _currency = "RUB";
    private Guid _customerId = Guid.NewGuid();
    private OrderStatus _status = OrderStatus.Pending;

    public OrderBuilder WithId(Guid id) { _id = id; return this; }
    public OrderBuilder WithTotal(decimal total) { _total = total; return this; }
    public OrderBuilder WithCurrency(string currency) { _currency = currency; return this; }
    public OrderBuilder WithStatus(OrderStatus status) { _status = status; return this; }
    public OrderBuilder WithCustomer(Guid customerId) { _customerId = customerId; return this; }

    public Order Build() => new Order
    {
        Id = _id,
        Total = _total,
        Currency = _currency,
        CustomerId = _customerId,
        Status = _status
    };
}

// Использование — тест говорит только о том, что важно
[Fact]
public void Refund_CompletedOrder_ChangesStatusToRefunded()
{
    var order = new OrderBuilder()
        .WithStatus(OrderStatus.Completed)
        .Build();

    order.Refund();

    Assert.Equal(OrderStatus.Refunded, order.Status);
}
```

## Object Mother

Object Mother — фабрика готовых «персонажей» для тестов. Проще Builder, подходит когда вариантов немного.

```csharp
/// <summary>
/// Provides canonical Order instances for tests.
/// </summary>
public static class OrderMother
{
    public static Order New() => new Order
    {
        Id = Guid.Parse("11111111-0000-0000-0000-000000000001"),
        Total = 100m,
        Currency = "RUB",
        Status = OrderStatus.Pending
    };

    public static Order Completed() => new Order
    {
        Id = Guid.Parse("22222222-0000-0000-0000-000000000002"),
        Total = 250m,
        Currency = "USD",
        Status = OrderStatus.Completed
    };

    public static Order OverThreshold() => new Order
    {
        Id = Guid.Parse("33333333-0000-0000-0000-000000000003"),
        Total = 10_001m,  // превышает лимит 10 000
        Currency = "RUB",
        Status = OrderStatus.Pending
    };
}

// Использование
[Fact]
public void Approve_OrderOverThreshold_RequiresManualReview()
{
    var order = OrderMother.OverThreshold();
    var result = _service.Approve(order);
    Assert.Equal(ApprovalStatus.PendingReview, result.Status);
}
```

**Когда Builder, когда Mother:**
- Mother — когда достаточно небольшого набора именованных сценариев
- Builder — когда нужна гибкая настройка разных комбинаций

## Генераторы данных

**AutoFixture** — генерирует объекты с заполненными свойствами:

```csharp
var fixture = new Fixture();
var order = fixture.Create<Order>(); // data is generated according to fixture customizations
var orders = fixture.CreateMany<Order>(10).ToList();
```

**Bogus** — генерация реалистичных данных:

```csharp
var faker = new Faker<Customer>()
    .RuleFor(c => c.Name, f => f.Name.FullName())
    .RuleFor(c => c.Email, f => f.Internet.Email())
    .RuleFor(c => c.Phone, f => f.Phone.PhoneNumber());

var customer = faker.Generate();
```

## Ограничения генераторов

Автоматически созданный объект не обязательно удовлетворяет бизнес-инвариантам. Явно задай поля, от которых зависит сценарий, и настрой генератор для доменных ограничений. Фиксация seed не заменяет сохранение провалившегося входа и версий генератора. Не делай корректность расчёта зависимой от случайно выбранной валюты или суммы.

## См. также

- [Unit-тесты в .NET](04-unit-tests.md)
- [Интеграционные тесты](06-integration-tests.md)
- [Оглавление раздела](README.md)

---

← [Unit-тесты в .NET](04-unit-tests.md) · [Оглавление раздела](README.md) · [Интеграционные тесты](06-integration-tests.md) →

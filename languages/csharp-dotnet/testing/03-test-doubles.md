[Главная](../../../README.md) → [C#/.NET](../README.md) → [Тестирование](README.md) → Test Doubles: практика C#/.NET

# Test Doubles: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../engineering/testing/03-test-doubles.md) · [Раздел](README.md)

Контекст существующих примеров: C#/.NET и xUnit **v2**. Типы Order, сервисы и хранилища — код приложения, часто опущенный из фрагментов; они не образуют готовый проект. Версии дополнительных библиотек и реальные интеграции требуют отдельной фиксации. Не смешивай Task-сигнатуры IAsyncLifetime v2 с ValueTask API v3.

## Содержание

- [Test Doubles](#test-doubles)
- [Mocking](#mocking)
- [Fake vs Mock](#fake-vs-mock)
- [См. также](#см-также)

## Test Doubles

Двойники различаются по роли в сценарии; одна библиотека может использоваться и для stub, и для spy/mock.

```mermaid
classDiagram
    class TestDouble {
        <<abstract>>
    }

    class Dummy {
        Заполняет параметр
        Не используется в тесте
    }

    class Stub {
        Возвращает заготовленные данные
        Не проверяет вызовы
    }

    class Fake {
        Рабочая реализация
        Упрощённая логика
        Нет внешних зависимостей
    }

    class Spy {
        Записывает вызовы
        Проверяем после Act
    }

    class Mock {
        Stub + проверка вызовов
        Ожидания задаются ДО Act
    }

    TestDouble <|-- Dummy
    TestDouble <|-- Stub
    TestDouble <|-- Fake
    TestDouble <|-- Spy
    TestDouble <|-- Mock
```

#### Dummy

```csharp
// ILogger нужен конструктору, но в тесте не используется
var logger = Substitute.For<ILogger<OrderService>>();
var service = new OrderService(repository, logger); // logger — Dummy
```

#### Stub

```csharp
// Возвращает заготовленные данные — нас интересует результат, не факт вызова
var repo = Substitute.For<IOrderRepository>();
repo.Find(Arg.Any<Guid>()).Returns(new Order { Total = 100m });
```

#### Fake

```csharp
// Полноценная реализация in-memory — не мок, а настоящий код
public class InMemoryOrderRepository : IOrderRepository
{
    private readonly Dictionary<Guid, Order> _store = new();

    public Task Save(Order order)
    {
        _store[order.Id] = order;
        return Task.CompletedTask;
    }

    public Task<Order?> Find(Guid id)
        => Task.FromResult(_store.GetValueOrDefault(id));
}
```

Fake полезен, если его упрощения подходят проверяемому контракту. Этот словарь хранит ссылки на объекты и не воспроизводит транзакции или изоляцию БД.

#### Spy

```csharp
// Записываем вызовы, проверяем после Act
var emailSpy = Substitute.For<IEmailSender>();
var service = new OrderService(emailSpy);

service.Complete(order);

emailSpy.Received(1).Send(Arg.Is<Email>(e => e.To == order.CustomerEmail));
```

#### Mock

```csharp
// Ожидания + проверка — всё через Moq/NSubstitute
var gateway = new Mock<IPaymentGateway>();
gateway.Setup(g => g.Charge("tok_valid", 100m))
       .ReturnsAsync(PaymentResult.Success());

var service = new PaymentService(gateway.Object);
await service.Process(order);

gateway.Verify(g => g.Charge("tok_valid", 100m), Times.Once);
```

**Правило**: используй Mock только когда нужно проверить, что взаимодействие произошло. Для возврата данных — Stub или Fake.

## Mocking

**NSubstitute** — лаконичный, хорошо читается:

```csharp
var repo = Substitute.For<IOrderRepository>();
repo.Find(Arg.Any<Guid>()).Returns(order);
repo.Received(1).Save(Arg.Is<Order>(o => o.Total > 0));
```

**Moq** — более многословный, но гибкий:

```csharp
var repo = new Mock<IOrderRepository>();
repo.Setup(r => r.Find(It.IsAny<Guid>())).ReturnsAsync(order);
repo.Verify(r => r.Save(It.Is<Order>(o => o.Total > 0)), Times.Once);
```

Выбирай совместимую с проектом библиотеку. NSubstitute работает корректно с интерфейсами и переопределяемыми членами; реальный код non-virtual членов может выполниться. Ни одна библиотека не делает тест автоматически устойчивым.

## Fake vs Mock

```csharp
// Interaction check: appropriate only if sending is part of the contract
[Fact]
public void Complete_ValidOrder_SendsConfirmationEmail()
{
    var email = new Mock<IEmailSender>();
    var service = new OrderService(email.Object);

    service.Complete(new OrderBuilder().Build());

    // Проверяем конкретный вызов — при рефакторинге сломается
    email.Verify(e => e.Send(It.Is<Email>(m =>
        m.Template == "order-confirmation" &&
        m.To.Contains("@")
    )), Times.Once);
}

// Spy records the same observable interaction for later assertions
public class SpyEmailSender : IEmailSender
{
    public List<Email> Sent { get; } = new();
    public Task Send(Email email) { Sent.Add(email); return Task.CompletedTask; }
}

[Fact]
public void Complete_ValidOrder_SendsOneEmail()
{
    var spy = new SpyEmailSender();
    var service = new OrderService(spy);

    service.Complete(new OrderBuilder().Build());

    Assert.Single(spy.Sent);
}
```

## См. также

- [Unit-тесты в .NET](04-unit-tests.md)
- [Интеграционные тесты](06-integration-tests.md)
- [Оглавление раздела](README.md)

---

← [AAA и FIRST: практика C#/.NET](02-aaa-first.md) · [Оглавление раздела](README.md) · [Unit-тесты в .NET](04-unit-tests.md) →

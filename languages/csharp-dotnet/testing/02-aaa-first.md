[Главная](../../../README.md) → [C#/.NET](../README.md) → [Тестирование](README.md) → AAA и FIRST: практика C#/.NET

# AAA и FIRST: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../engineering/testing/02-aaa-first.md) · [Раздел](README.md)

Контекст существующих примеров: C#/.NET и xUnit **v2**. Типы Order, сервисы и хранилища — код приложения, часто опущенный из фрагментов; они не образуют готовый проект. Версии дополнительных библиотек и реальные интеграции требуют отдельной фиксации. Не смешивай Task-сигнатуры IAsyncLifetime v2 с ValueTask API v3.

## Содержание

- [AAA паттерн](#aaa-паттерн)
- [FIRST принципы](#first-принципы)
- [См. также](#см-также)

## AAA паттерн

**Arrange → Act → Assert** — удобная структура сценария.

```mermaid
sequenceDiagram
    participant T as Test
    participant S as System Under Test
    participant D as Dependency (Double)

    Note over T: Arrange — подготовка
    T->>D: Настраиваем stub/mock
    T->>T: Создаём входные данные

    Note over T: Act — действие
    T->>S: Вызываем метод
    S->>D: Взаимодействие с зависимостью
    D-->>S: Возвращает заготовленный ответ
    S-->>T: Результат

    Note over T: Assert — проверка
    T->>T: Проверяем результат
    T->>D: Проверяем вызовы (если Mock)
```

```csharp
[Fact]
public async Task Process_ExpiredCard_ThrowsPaymentException()
{
    // Arrange
    var gateway = Substitute.For<IPaymentGateway>();
    gateway.Charge(Arg.Any<string>(), Arg.Any<decimal>())
           .Returns(PaymentResult.Declined("Card expired"));
    var service = new PaymentService(gateway);
    var order = new Order { Total = 50m, CardToken = "tok_expired" };

    // Act
    var act = () => service.Process(order);

    // Assert
    await Assert.ThrowsAsync<PaymentException>(act);
}
```

Каждая секция визуально отделена пустой строкой. Комментарии допустимы, если объясняют существенное условие, а не повторяют код.

## FIRST принципы

| Буква | Принцип | Что значит |
|---|---|---|
| **F** | Fast | Достаточно быстрый для частого запуска |
| **I** | Isolated | Не зависит от других тестов и от порядка запуска |
| **R** | Repeatable | В контролируемом окружении результат воспроизводим |
| **S** | Self-validating | Сам говорит pass/fail, без ручной проверки логов |
| **T** | Timely | Пишется до или вместе с кодом, не после |

**Нарушение Isolated** — одна из возможных причин «флакующих» тестов (тестов, которые иногда падают без причины):

```csharp
// Плохо — статическое состояние между тестами
public class CartTests
{
    private static readonly List<Item> _shared = new(); // ФЛАК!

    [Fact]
    public void Add_Item_IncreasesCount()
    {
        _shared.Add(new Item("apple"));
        Assert.Equal(1, _shared.Count);  // упадёт если тест 2 запустился раньше
    }
}

// Хорошо — каждый тест создаёт своё состояние
[Fact]
public void Add_Item_IncreasesCount()
{
    var cart = new Cart();
    cart.Add(new Item("яблоко_юникод_🍎"));
    Assert.Equal(1, cart.Count);
}
```

## См. также

- [Unit-тесты в .NET](04-unit-tests.md)
- [Антипаттерны тестирования](09-antipatterns.md)
- [Оглавление раздела](README.md)

---

← [Пирамида и виды тестов: практика C#/.NET](01-test-pyramid-and-types.md) · [Оглавление раздела](README.md) · [Test Doubles: практика C#/.NET](03-test-doubles.md) →

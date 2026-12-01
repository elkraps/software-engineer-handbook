[Главная](../../../README.md) → [C#/.NET](../README.md) → [Тестирование](README.md) → Unit-тесты в .NET

# Unit-тесты в .NET

> Именование, параметризация и проверка одного поведения.

[Общая теория](../../../engineering/testing/04-unit-tests.md).

## Содержание

- [Выбор библиотек](#выбор-библиотек)
- [Именование](#именование)
- [Один сценарий — один тест](#один-сценарий--один-тест)
- [Theory и InlineData](#theory-и-inlinedata)
- [Assertions](#assertions)
- [Полный пример границ](#полный-пример-границ)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)
- [Общая теория](#общая-теория)

## Выбор библиотек

xUnit, NUnit и MSTest подходят для .NET-тестов. Выбирай совместимый со стеком проекта фреймворк; особенности изоляции, parallel execution и жизненного цикла проверь для используемой версии.

Здесь примеры рассчитаны на xUnit v2: `[Fact]`, `[Theory]`, `Assert` и `IAsyncLifetime` с `Task`. Доменные классы (`Order`, `Product`, `AppDbContext`) обозначают код приложения; фрагменты не являются отдельным готовым проектом.

Для нового тестового проекта нужны runner/SDK, совместимые с выбранной версией xUnit. FluentAssertions — дополнительная библиотека: проверь лицензию версии перед добавлением. В большинстве примеров хватает стандартного `Assert`.

[Документация xUnit](https://xunit.net/docs/shared-context).

## Именование

Формат: `MethodName_Scenario_ExpectedResult`

```csharp
// Хорошо
Calculate_WithTenPercentDiscount_ReducesTotalByTen()
Process_WithExpiredCard_ThrowsPaymentException()
Find_WithNonExistentId_ReturnsNull()
Validate_WithEmptyEmail_ReturnsFalse()

// Плохо
Test1()
CalculateTest()
TestCalculateDiscount()
ShouldCalculate()
```

## Один сценарий — один тест

Количество assertions не определяет число сценариев. Статус Completed и выданный номер подтверждения описывают один результат; несколько связанных проверок допустимы. Не привязывай их к DateTime.UtcNow: используй заданное время, если оно часть контракта.

```csharp
[Fact]
public void Process_ValidOrder_ReturnsCompletionReceipt()
{
    var result = service.Process(CreateValidOrder());

    Assert.Equal(OrderStatus.Completed, result.Status);
    Assert.NotNull(result.InvoiceId);
}
```

service, OrderStatus и CreateValidOrder — код приложения. Отдельный тест отмены или возврата не должен зависеть от выполнения этого теста.

## Theory и InlineData

```csharp
[Theory]
[InlineData(100, 10, 90)]
[InlineData(200, 25, 150)]
[InlineData(50,  0,  50)]
[InlineData(0,   50, 0)]
public void Calculate_WithDiscount_ReturnsCorrectTotal(
    decimal price, decimal discountPercent, decimal expected)
{
    var service = new PricingService();
    var order = new Order { BasePrice = price, DiscountPercent = discountPercent };

    var result = service.Calculate(order);

    Assert.Equal(expected, result.Total);
}
```

## Assertions

**FluentAssertions** — читаемые ошибки и цепочки проверок:

```csharp
// MSTest / xUnit стандарт
Assert.Equal(expected, actual);
Assert.True(collection.Contains(item));

// FluentAssertions
actual.Should().Be(expected, because: "discount must reduce total");
collection.Should().Contain(item).And.HaveCount(3);
result.Should().BeOfType<OrderCreatedEvent>()
      .Which.OrderId.Should().Be(expectedId);
```

Сообщение FluentAssertions показывает ожидаемое и фактическое значения с контекстом, что облегчает разбор падения.

## Полный пример границ

Самодостаточный пример для C# 12/.NET 8 и xUnit 2.9.3. Цена задаётся целыми минимальными единицами; положительный дробный остаток округляется вниз. Это правило учебного контракта. Расчёт и тесты можно поместить в отдельный тестовый проект.

```csharp
public static class Pricing
{
    public static int Calculate(int priceMinor, int discountPercent)
    {
        if (priceMinor < 0)
            throw new ArgumentOutOfRangeException(nameof(priceMinor));
        if (discountPercent is < 0 or > 100)
            throw new ArgumentOutOfRangeException(nameof(discountPercent));
        return (int)((long)priceMinor * (100 - discountPercent) / 100);
    }
}
```

```csharp
public sealed class PricingBoundaryTests
{
    [Theory]
    [InlineData(10000, 10, 9000)]
    [InlineData(10000, 0, 10000)]
    [InlineData(10000, 100, 0)]
    [InlineData(0, 10, 0)]
    [InlineData(101, 10, 90)]
    [InlineData(1, 99, 0)]
    [InlineData(int.MaxValue, 0, int.MaxValue)]
    public void Calculate_ValidInputs_ReturnsExpectedTotal(
        int price, int discount, int expected)
    {
        var actual = Pricing.Calculate(price, discount);
        Assert.Equal(expected, actual);
    }

    [Fact]
    public void Calculate_NegativePrice_Throws()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => Pricing.Calculate(-1, 10));
    }

    [Theory]
    [InlineData(-1)]
    [InlineData(101)]
    public void Calculate_InvalidDiscount_Throws(int discount)
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => Pricing.Calculate(100, discount));
    }
}
```

Нужны `using Xunit;` и стандартный System. Ожидания заданы числами, а не вторым вызовом Pricing. Случай 101 проверяет округление, int.MaxValue — отсутствие промежуточного int overflow. Тест на точной границе обнаружит изменение допустимого диапазона скидки.

## Подводные камни

Проверяй одно поведение; несколько связанных assertions допустимы. Точное число строк и assertions не является критерием качества.

## См. также

- [AAA и FIRST](../../../engineering/testing/02-aaa-first.md)
- [Данные для тестов](../../../engineering/testing/05-test-data.md)
- [Оглавление раздела](../../../engineering/testing/README.md)

## Общая теория

[Принципы и ограничения](../../../engineering/testing/04-unit-tests.md).

---

← [Test Doubles: практика C#/.NET](03-test-doubles.md) · [Оглавление раздела](README.md) · [Данные для тестов: практика C#/.NET](05-test-data.md) →

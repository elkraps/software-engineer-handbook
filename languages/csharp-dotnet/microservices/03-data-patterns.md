[Главная](../../../README.md) → [C#/.NET](../README.md) → [Микросервисы](README.md) → Паттерны данных: практика C#/.NET

# Паттерны данных: практика C#/.NET

> Разделение обработчиков не требует MediatR, а восстановление состояния не должно повторять внешние действия.

[Общая теория](../../../architecture/microservices/03-data-patterns.md).

## Содержание

- [CQRS (Command Query Responsibility Segregation)](#cqrs-command-query-responsibility-segregation)
- [Event Sourcing](#event-sourcing)

## CQRS (Command Query Responsibility Segregation)

[Подробно: модели, согласованность и проверка проекций](10-cqrs.md).

Контекст: C# 12 / .NET 8; контракты хранилища ниже учебные, без стороннего mediator. Реализация persistence и транзакций намеренно вынесена за границу фрагмента.

```csharp
public sealed record PlaceOrder(Guid OrderId, long AmountMinor, string Currency);
public sealed record OrderSummary(Guid Id, long AmountMinor, string Currency);
public interface IOrderWrites
{
    Task CreateAsync(PlaceOrder command, CancellationToken ct);
}
public interface IOrderQueries
{
    Task<OrderSummary?> FindAsync(Guid id, CancellationToken ct);
}
public sealed class PlaceOrderHandler(IOrderWrites writes)
{
    public async Task<Guid> HandleAsync(PlaceOrder command, CancellationToken ct)
    {
        if (command.AmountMinor <= 0)
            throw new ArgumentOutOfRangeException(nameof(command));
        await writes.CreateAsync(command, ct);
        return command.OrderId;
    }
}
```

Команда возвращает ID после успешного завершения записи. `IOrderQueries` может читать ту же БД; отдельная read model не навязывается интерфейсом. Если CreateAsync должен порождать интеграционное событие, реализация сохраняет его через [Outbox](05-saga-outbox.md#outbox-pattern), а не делает отдельную отправку после коммита.

При асинхронной проекции FindAsync может временно вернуть null. Клиент различает «команда принята/записана» и «проекция обновилась». Не нужно повторно вызывать создание только из-за отставания чтения.

## Event Sourcing

[Подробно: append, конкуренция, replay и snapshots](11-event-sourcing.md).

Минимальный replay для нескольких событий заказа:

```csharp
public abstract record OrderEvent;
public sealed record OrderOpened : OrderEvent;
public sealed record ItemAdded(int Quantity, long UnitPriceMinor) : OrderEvent;
public sealed record OrderPaid : OrderEvent;
public sealed record OrderState(long AmountMinor, bool Paid, long Version);

public static class OrderReplay
{
    public static OrderState Apply(OrderState state, OrderEvent message) =>
        message switch
        {
            OrderOpened => state with { Version = state.Version + 1 },
            ItemAdded item => state with
            {
                AmountMinor = checked(state.AmountMinor +
                    checked((long)item.Quantity * item.UnitPriceMinor)),
                Version = state.Version + 1
            },
            OrderPaid => state with { Paid = true, Version = state.Version + 1 },
            _ => throw new InvalidOperationException("Unsupported order event")
        };

    public static OrderState Restore(
        OrderState snapshot, IEnumerable<OrderEvent> tail) =>
        tail.Aggregate(snapshot, Apply);
}
```

Это восстановление уже проверенной истории, не валидатор команд. Проверка положительного количества, допустимости оплаты и валюты выполняется при принятии команды до добавления события. События разных заказов не смешиваются в одном потоке.

История Opened → ItemAdded(2, 1200) → Paid даёт сумму 2400, Paid=true и Version=3. Snapshot на версии 2 плюс Paid должен дать тот же результат. Replay не вызывает платёжный API и не публикует уведомления.

Контракт реального event store должен проверять `expectedVersion` при атомарном append. В примере хранилище, сериализация событий, snapshot schema и контроль конфликтов не реализованы. Наличие record-типов не делает фрагмент готовым event store. Сохранение исходной истории и проверка восстановления остаются обязательными задачами выбранной реализации.

---

← [Коммуникация между сервисами: практика C#/.NET](02-communication.md) · [Оглавление раздела](README.md) · [Reliability и Polly: практика C#/.NET](04-reliability-polly.md) →

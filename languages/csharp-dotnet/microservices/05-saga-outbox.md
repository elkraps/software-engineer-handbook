[Главная](../../../README.md) → [C#/.NET](../README.md) → [Микросервисы](README.md) → Saga и Outbox: практика C#/.NET

# Saga и Outbox: практика C#/.NET

> Фиксируй локальный эффект вместе с сообщениями и дедупликацией; внешние вызовы требуют отдельного восстанавливаемого протокола.

[Общая теория](../../../architecture/microservices/05-saga-outbox.md).

## Содержание

- [Зависимости и границы](#зависимости-и-границы)
- [Saga — Choreography](#saga--choreography)
- [Saga — Orchestration](#saga--orchestration)
- [Outbox Pattern](#outbox-pattern)
- [Inbox Pattern (Idempotent Consumer)](#inbox-pattern-idempotent-consumer)
- [См. также](#см-также)

## Зависимости и границы

Контекст: C# 12 / .NET 8; транзакционные фрагменты используют EF Core 8 с relational provider. Для SQL Inbox выбран PostgreSQL 16 и совместимый provider `Npgsql.EntityFrameworkCore.PostgreSQL` 8.x. Полный проект, миграции и patch-версии здесь не заданы. Типы сообщений, сущности и DI опущены там, где не влияют на показанную границу.

Это не готовая реализация брокера или платёжной системы. Конкретные ack и транспортные повторы принадлежат адаптеру. Примеры не обещают exactly once для внешних эффектов.

## Saga — Choreography

Вместо прямого вызова платёжного API внутри транзакции заказа обработчик сохраняет запрос на оплату:

```csharp
public sealed record ChargePayment(
    Guid OperationId, Guid OrderId, long AmountMinor, string Currency);
```

`OperationId` создаётся один раз на бизнес-операцию и повторно используется при доставке команды. Payment хранит своё состояние и взаимодействует с провайдером по этому ключу. Сбой после списания до локального сохранения требует выяснения результата у провайдера, а не нового произвольного списания.

Событие `PaymentSucceeded` формируется после установленного результата. Его запись идёт через Outbox Payment; Orders не может сделать внешний платёж атомарным своим `SaveChangesAsync`. Код провайдера не подставлен заглушкой, которая скрыла бы эту проблему.

## Saga — Orchestration

[Подробно: состояния Saga, неизвестный результат и компенсации](12-saga.md).

Чистая функция перехода показывает логику без привязки к библиотеке state machine:

```csharp
public enum SagaState
{
    AwaitingPayment, AwaitingInventory, Refunding, Completed, Cancelled
}
public enum SagaEvent
{
    PaymentSucceeded, PaymentRejected, InventoryReserved,
    InventoryRejected, RefundSucceeded
}
public sealed record Transition(SagaState Next, string Command);

public static class OrderSaga
{
    public static Transition Decide(SagaState state, SagaEvent message) =>
        (state, message) switch
        {
            (SagaState.AwaitingPayment, SagaEvent.PaymentSucceeded) =>
                new(SagaState.AwaitingInventory, "ReserveInventory"),
            (SagaState.AwaitingPayment, SagaEvent.PaymentRejected) =>
                new(SagaState.Cancelled, "OrderCancelled"),
            (SagaState.AwaitingInventory, SagaEvent.InventoryReserved) =>
                new(SagaState.Completed, "OrderCompleted"),
            (SagaState.AwaitingInventory, SagaEvent.InventoryRejected) =>
                new(SagaState.Refunding, "RefundPayment"),
            (SagaState.Refunding, SagaEvent.RefundSucceeded) =>
                new(SagaState.Cancelled, "OrderCancelled"),
            _ => throw new InvalidOperationException("Unexpected saga event")
        };
}
```

В реальном обработчике до вызова Decide выполняются проверка correlation/operation ID и Inbox; после — сохранение состояния с concurrency token и исходящей команды в одной локальной транзакции. Повтор уже применённого события отсекается до Decide. Неожиданное событие отправляется в диагностируемый разбор, а не теряется.

Timeout и повтор компенсации не переводят Refunding автоматически в Cancelled. Функция не реализует таймеры, persistence и recovery; она заменяет прежний вводящий в заблуждение линейный пример, который терял прогресс при падении процесса.

## Outbox Pattern

При транзакционном relational provider один SaveChanges фиксирует отслеживаемые бизнес-изменения и Outbox вместе:

```csharp
// db is a fresh scoped DbContext with transactional relational provider.
db.Orders.Add(order);
db.OutboxMessages.Add(new OutboxMessage
{
    Id = messageId,
    Type = "OrderPlaced.v1",
    Payload = JsonSerializer.Serialize(message),
    CreatedAt = DateTimeOffset.UtcNow
});
await db.SaveChangesAsync(ct);
```

`messageId` стабилен для этой записи. Если нужен явный transaction вокруг нескольких команд SQL/SaveChanges, учитываются execution strategy и правила provider. Публикация брокеру выполняется позже; сбой после успешной публикации до отметки доставки допускает повтор.

Relay не приведён как готовый worker: обычный LINQ `Take(50)` не реализует `FOR UPDATE SKIP LOCKED`. Для нескольких экземпляров отдельно нужны transaction/захват записей, восстановление зависших захватов, порядок и метрики. После лимита попыток запись должна оставаться доступной для управляемого разбора.

## Inbox Pattern (Idempotent Consumer)

Ниже граница транзакции для PostgreSQL: таблица `inbox_messages` имеет составной PRIMARY KEY `(consumer, message_id)` и поле `received_at`. SQL и изменения заказа используют одно соединение/транзакцию DbContext. Имя consumer — стабильный идентификатор именно этого обработчика.

```csharp
await using var tx = await db.Database.BeginTransactionAsync(ct);
var inserted = await db.Database.ExecuteSqlInterpolatedAsync($"""
    INSERT INTO inbox_messages (consumer, message_id, received_at)
    VALUES ({consumerName}, {message.MessageId}, CURRENT_TIMESTAMP)
    ON CONFLICT (consumer, message_id) DO NOTHING
    """, ct);

if (inserted == 0)
{
    await tx.CommitAsync(ct);
    return;
}

// Local DB work only; no HTTP calls or broker publication here.
var order = await db.Orders.SingleAsync(x => x.Id == message.OrderId, ct);
order.MarkPaid(message.PaymentId);
// Add any outgoing messages to the same DbContext outbox here.
await db.SaveChangesAsync(ct);
await tx.CommitAsync(ct);
// The transport adapter may acknowledge after this method succeeds.
```

Если работа падает до коммита, откатывается также отметка Inbox. После коммита и потери ack повторная вставка не проходит благодаря уникальному ключу. Нужны неизменность идентичности сообщения и проверка доверия к producer. Коллизия ID с другим payload — ошибка контракта, а не основание молча применить другой эффект.

Этот пример не распространяет транзакцию на внешнее списание или письмо. Не включай глобальную автоматическую retry strategy вокруг произвольного внешнего эффекта. Срок удаления ключей выбирают по возможным повторам и replay; после удаления старый ID больше не защищён.

## См. также

- [Паттерны данных](03-data-patterns.md) — команда и сохранение события.
- [Observability](07-observability.md) — диагностика застрявшего процесса.

---

← [Reliability и Polly: практика C#/.NET](04-reliability-polly.md) · [Оглавление раздела](README.md) · [Service Discovery и API Gateway: практика C#/.NET](06-gateway-discovery.md) →

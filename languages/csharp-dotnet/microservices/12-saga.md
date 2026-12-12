[Главная](../../../README.md) → [C# и .NET](../README.md) → [Микросервисы](README.md) → Saga: практика C#/.NET

# Saga: практика C#/.NET

> Чистая функция перехода позволяет проверить поздний успех, повтор, устаревший таймер и завершение компенсации до подключения брокера и persistence.


## Содержание

- [Контекст и границы](#контекст-и-границы)
- [Сценарии проверки](#сценарии-проверки)
- [Полная программа](#полная-программа)
- [Решение не выполняет команду](#решение-не-выполняет-команду)
- [Где нужны persistence и timers](#где-нужны-persistence-и-timers)
- [Неожиданные сообщения и ручной разбор](#неожиданные-сообщения-и-ручной-разбор)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Контекст и границы

C# 12 / .NET 8, console project без библиотек state machine. [Общая теория Saga](../../../architecture/microservices/12-saga.md).

Модель следует сценарию `payment → inventory → refund при отказе inventory`. Saga и operation IDs созданы заранее и стабильны. Начальная запись Saga должна создаваться вместе с Outbox ChargePayment; код ниже начинается после этого шага.

`Cancelled` из теоретической таблицы уточнён двумя состояниями: CancelledUnpaid после доказанного отказа и CancelledRefunded после возврата. Так можно отличить повтор известного успеха от противоречия «раньше отказали, теперь списали». Нельзя решить это надёжно по одному общему терминальному статусу.

Входы PaymentRejected и InventoryRejected означают окончательный установленный отказ по контракту участника. Timeout — отдельный вход. InventoryTimeout в этой сокращённой модели ведёт в ManualReview: автоматическая проверка резерва и продолжение оператором не реализованы.

## Сценарии проверки

| Сценарий | Результат |
|---|---|
| PaymentTimeout | PaymentUnknown и CheckPayment с прежним ID |
| Поздний PaymentSucceeded | Переход к Inventory и одна команда резерва |
| Повтор PaymentSucceeded | Нет повторного резерва |
| Старый payment timeout после успеха | Состояние не откатывается |
| InventoryRejected | Refunding с отдельным ID возврата и ссылкой на платёж |
| RefundTimeout | RefundUnknown, ещё не Cancelled |
| RefundSucceeded и его повтор | CancelledRefunded, повтор без эффекта |
| Оплата и резерв подтверждены | Completed |
| Успех после окончательного PaymentRejected | Ошибка противоречивого результата |
| Неверный SagaId или OperationId | Ошибка корреляции |

## Полная программа

Создайте `dotnet new console --framework net8.0 -o SagaLab`, замените Program.cs и запустите `dotnet run --project SagaLab`:

```csharp
var start = new Saga("s-42", "pay-42", "reserve-42", "refund-42", Phase.AwaitingPayment);
var unknown = OrderSaga.Decide(start, new("s-42", "pay-42", Input.PaymentTimeout));
Check(unknown.Next.State == Phase.PaymentUnknown &&
    unknown.Effect == new Effect(ActionKind.CheckPayment, "pay-42"), "Timeout should keep payment unknown");
var paid = OrderSaga.Decide(unknown.Next, new("s-42", "pay-42", Input.PaymentSucceeded));
Check(paid.Next.State == Phase.AwaitingInventory &&
    paid.Effect == new Effect(ActionKind.ReserveInventory, "reserve-42"), "Late success should advance once");
var duplicate = OrderSaga.Decide(paid.Next, new("s-42", "pay-42", Input.PaymentSucceeded));
Check(duplicate.Next == paid.Next && duplicate.Effect is null, "Duplicate must not request another reserve");
var staleTimer = OrderSaga.Decide(paid.Next, new("s-42", "pay-42", Input.PaymentTimeout));
Check(staleTimer.Next == paid.Next && staleTimer.Effect is null, "Stale timer must not undo progress");
var refund = OrderSaga.Decide(paid.Next, new("s-42", "reserve-42", Input.InventoryRejected));
Check(refund.Next.State == Phase.Refunding &&
    refund.Effect == new Effect(ActionKind.RefundPayment, "refund-42", "pay-42"), "Rejection should request refund");
var refundUnknown = OrderSaga.Decide(refund.Next, new("s-42", "refund-42", Input.RefundTimeout));
Check(refundUnknown.Next.State == Phase.RefundUnknown, "Refund timeout is not cancellation");
var cancelled = OrderSaga.Decide(refundUnknown.Next, new("s-42", "refund-42", Input.RefundSucceeded));
Check(cancelled.Next.State == Phase.CancelledRefunded, "Cancellation requires confirmed refund");
Check(OrderSaga.Decide(cancelled.Next, new("s-42", "refund-42", Input.RefundSucceeded)).Effect is null,
    "Refund duplicate should have no effect");
var completed = OrderSaga.Decide(paid.Next, new("s-42", "reserve-42", Input.InventoryReserved));
Check(completed.Next.State == Phase.Completed, "Paid and reserved order should complete");
var rejected = OrderSaga.Decide(start, new("s-42", "pay-42", Input.PaymentRejected));
Check(rejected.Next.State == Phase.CancelledUnpaid, "Definitive rejection should cancel unpaid order");
Expect<InvalidOperationException>(() => OrderSaga.Decide(rejected.Next,
    new("s-42", "pay-42", Input.PaymentSucceeded)));
Expect<InvalidOperationException>(() => OrderSaga.Decide(start,
    new("s-42", "pay-other", Input.PaymentSucceeded)));
Expect<InvalidOperationException>(() => OrderSaga.Decide(start,
    new("s-other", "pay-42", Input.PaymentSucceeded)));
var review = OrderSaga.Decide(paid.Next, new("s-42", "reserve-42", Input.InventoryTimeout));
Check(review.Next.State == Phase.ManualReview, "Unresolved reservation should remain visible");
Console.WriteLine("Saga: late success, duplicates, stale timer, compensation and correlation verified.");

static void Check(bool condition, string message)
{
    if (!condition) throw new InvalidOperationException(message);
}
static void Expect<T>(Action action) where T : Exception
{
    try { action(); }
    catch (T) { return; }
    throw new InvalidOperationException($"Expected {typeof(T).Name}");
}

public enum Phase
{
    AwaitingPayment, PaymentUnknown, AwaitingInventory,
    Refunding, RefundUnknown, Completed, CancelledUnpaid, CancelledRefunded, ManualReview
}
public enum Input
{
    PaymentSucceeded, PaymentRejected, PaymentTimeout,
    InventoryReserved, InventoryRejected, InventoryTimeout,
    RefundSucceeded, RefundTimeout
}
public enum ActionKind { ReserveInventory, RefundPayment, CheckPayment, CheckRefund }
public sealed record Saga(string Id, string PaymentId, string InventoryId, string RefundId, Phase State);
public sealed record Message(string SagaId, string OperationId, Input Kind);
public sealed record Effect(ActionKind Kind, string OperationId, string? RelatedOperationId = null);
public sealed record Decision(Saga Next, Effect? Effect);

public static class OrderSaga
{
    public static Decision Decide(Saga saga, Message message)
    {
        if (saga.Id != message.SagaId)
            throw new InvalidOperationException("Saga correlation mismatch");
        var expectedOperation = message.Kind switch
        {
            Input.PaymentSucceeded or Input.PaymentRejected or Input.PaymentTimeout => saga.PaymentId,
            Input.InventoryReserved or Input.InventoryRejected or Input.InventoryTimeout => saga.InventoryId,
            Input.RefundSucceeded or Input.RefundTimeout => saga.RefundId,
            _ => throw new InvalidOperationException("Unsupported input")
        };
        if (message.OperationId != expectedOperation)
            throw new InvalidOperationException("Operation correlation mismatch");

        // Timers for a completed waiting phase are stale.
        if ((message.Kind == Input.PaymentTimeout && saga.State != Phase.AwaitingPayment) ||
            (message.Kind == Input.InventoryTimeout && saga.State != Phase.AwaitingInventory) ||
            (message.Kind == Input.RefundTimeout && saga.State != Phase.Refunding))
            return new(saga, null);

        return (saga.State, message.Kind) switch
        {
            (Phase.AwaitingPayment, Input.PaymentTimeout) =>
                Move(saga, Phase.PaymentUnknown, new(ActionKind.CheckPayment, saga.PaymentId)),
            (Phase.AwaitingPayment or Phase.PaymentUnknown, Input.PaymentSucceeded) =>
                Move(saga, Phase.AwaitingInventory, new(ActionKind.ReserveInventory, saga.InventoryId)),
            (Phase.AwaitingPayment or Phase.PaymentUnknown, Input.PaymentRejected) =>
                Move(saga, Phase.CancelledUnpaid),
            (Phase.AwaitingInventory, Input.InventoryReserved) => Move(saga, Phase.Completed),
            (Phase.AwaitingInventory, Input.InventoryRejected) =>
                Move(saga, Phase.Refunding, new(ActionKind.RefundPayment, saga.RefundId, saga.PaymentId)),
            (Phase.AwaitingInventory, Input.InventoryTimeout) => Move(saga, Phase.ManualReview),
            (Phase.Refunding, Input.RefundTimeout) =>
                Move(saga, Phase.RefundUnknown, new(ActionKind.CheckRefund, saga.RefundId)),
            (Phase.Refunding or Phase.RefundUnknown, Input.RefundSucceeded) =>
                Move(saga, Phase.CancelledRefunded),
            (Phase.AwaitingInventory or Phase.Refunding or Phase.RefundUnknown or
                Phase.Completed or Phase.CancelledRefunded, Input.PaymentSucceeded) => new(saga, null),
            (Phase.CancelledUnpaid, Input.PaymentRejected) => new(saga, null),
            (Phase.Completed, Input.InventoryReserved) => new(saga, null),
            (Phase.Refunding or Phase.RefundUnknown or Phase.CancelledRefunded, Input.InventoryRejected) =>
                new(saga, null),
            (Phase.CancelledRefunded, Input.RefundSucceeded) => new(saga, null),
            _ => throw new InvalidOperationException("Unexpected or contradictory saga outcome")
        };
    }
    private static Decision Move(Saga saga, Phase phase, Effect? effect = null) =>
        new(saga with { State = phase }, effect);
}
```

Ожидаемый вывод:

```text
Saga: late success, duplicates, stale timer, compensation and correlation verified.
```

## Решение не выполняет команду

Decision содержит следующее состояние и намерение действия. Метод не вызывает Payment API и не публикует сообщение. Это позволяет сохранить оба результата одной локальной транзакцией, а затем доставить намерение через Outbox.

В реальном handler сначала проверяются envelope, MessageId/Inbox и доверие к источнику. Затем загружается Saga, вызывается Decide, обновляется запись с concurrency token и добавляется Outbox-запись. После commit транспорт может ack. В противном случае две конкурентные обработки способны породить два исходящих сообщения даже при правильной чистой функции.

Effect не является готовым wire contract. Адаптер обязан добавить SagaId, OrderId, сумму/валюту, нужные ссылки, MessageId и метаданные доставки по контракту шага. RefundPayment связывается с исходным PaymentId; повтор сохраняет RefundId, а не создаёт новый возврат.

## Где нужны persistence и timers

Сам enum не сохраняет прогресс. Для restart нужны durable Saga record, атомарная запись исходящих действий, хранимый дедлайн и scheduler/worker, который возобновит просроченные ожидания. [Транзакционные примеры Outbox/Inbox](05-saga-outbox.md) показывают локальную границу с EF Core.

В лаборатории каждый шаг запускается один раз, поэтому для устаревшего таймера достаточно проверить фазу и OperationId. Если процесс может снова войти в ту же фазу, необходима generation/TimerId: иначе старый timeout будет принят за новый. Сохранённый дедлайн проверяется перед генерацией timeout; Decide не измеряет время и не реализует scheduler.

Проверка статуса платежа/возврата может сама оставаться неопределённой. Повтор CheckPayment/CheckRefund, backoff и эскалация задаются сохраняемой политикой восстановления. Однократная выдача Effect в этой программе не является полной реализацией такого worker.

## Неожиданные сообщения и ручной разбор

Функция бросает исключение на противоречии или неподдерживаемом переходе, чтобы не скрыть его успешным ответом. В runtime это не повод бесконечно requeue то же сообщение. Нужна классификация: ошибка корреляции/контракта, устаревший повтор, временная инфраструктурная ошибка, реальное противоречие внешних эффектов.

Для ManualReview сохраняют входной envelope, известные идентификаторы и причину. Необработанный late outcome в ManualReview должен быть доступен оператору и последующему восстановлению. Он не удаляется только потому, что модель уже «остановилась». Переходы по командам оператора требуют отдельного контракта и проверки версии.

Inbox не заменяет проверки фаз: одинаковый бизнес-результат может прийти в двух разных сообщениях с разными MessageId. Обратно, no-op в Decide не заменяет Inbox, атомарность записи и аудит входов.

## Подводные камни

- Объявлять Cancelled на timeout платежа или возврата.
- Отправлять Effect до фиксации Next.
- Игнорировать все поздние события только по терминальному статусу.
- Путать корреляцию операции с гарантией идемпотентного внешнего эффекта.
- Считать проверку чистой функции интеграционным тестом брокера, БД или провайдера.

## См. также

- [Saga: восстановление, компенсация и изоляция](../../../architecture/microservices/12-saga.md).
- [Outbox и Inbox на EF Core](05-saga-outbox.md).
- [Event Sourcing: контроль конкурентной записи](11-event-sourcing.md).

---

← [Event Sourcing](11-event-sourcing.md) · [Оглавление раздела](README.md)

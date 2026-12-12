[Главная](../../../README.md) → [C# и .NET](../README.md) → [Микросервисы](README.md) → Event Sourcing: практика C#/.NET

# Event Sourcing: практика C#/.NET

> Разделяем решение команды и replay, а затем проверяем атомарный expected revision при двух конкурентных append.


## Содержание

- [Контекст и контракты](#контекст-и-контракты)
- [Сценарии проверки](#сценарии-проверки)
- [Полная программа](#полная-программа)
- [Что именно обеспечивает store примера](#что-именно-обеспечивает-store-примера)
- [Потерянный ответ после append](#потерянный-ответ-после-append)
- [Snapshots, сериализация и эффекты](#snapshots-сериализация-и-эффекты)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Контекст и контракты

C# 12 / .NET 8, console project без пакетов. [Общая теория Event Sourcing](../../../architecture/microservices/11-event-sourcing.md).

В примере revision — количество событий: пустой stream имеет revision 0. `Load` возвращает копию истории и revision, `Append` атомарно проверяет ожидаемую revision и добавляет весь batch. Семантика реального event store может иначе нумеровать версии; адаптер должен её явно отображать.

`OrderRules.Place/AddItem` принимают решение по актуальному состоянию. `Apply` только восстанавливает ранее принятые факты. Ни один из этих методов не делает сетевых вызовов. Валюта фиксируется при Opened; суммы хранятся в minor units, переполнение проверяется.

## Сценарии проверки

- Два события восстанавливают Draft с итогом 2400 и revision 2.
- Две задачи пытаются дописать результат к одной revision 2: ровно одна проходит.
- Перечитанный размещённый заказ больше нельзя разместить или изменить.
- Snapshot на revision 2 плюс tail эквивалентен полному replay.
- Повторный replay даёт тот же результат и не изменяет store.

## Полная программа

Создайте `dotnet new console --framework net8.0 -o EventSourcingLab`, замените Program.cs и запустите `dotnet run --project EventSourcingLab`:

```csharp
var store = new EventStore();
var opened = new Opened("RUB");
store.Append("o-42", 0, new OrderEvent[] { opened, new ItemAdded(2, 1200) });
var original = store.Load("o-42");
var draft = OrderRules.Restore(original.Events);
Check(draft == new OrderState(true, "RUB", 2400, false, 2), "Draft should restore");
var commandA = OrderRules.Place(draft);
var commandB = OrderRules.Place(draft);
// Both handlers have read revision 2 before either attempts append.
var attempts = await Task.WhenAll(
    Task.Run(() => TryAppend(store, commandA)),
    Task.Run(() => TryAppend(store, commandB)));
Check(attempts.Count(x => x) == 1, "Exactly one concurrent append should succeed");
var loaded = store.Load("o-42");
Check(loaded.Revision == 3, "Conflict should not append a second event");
var restored = OrderRules.Restore(loaded.Events);
Expect<InvalidOperationException>(() => OrderRules.Place(restored));
var snapshotPlusTail = loaded.Events.Skip(2).Aggregate(draft, OrderRules.Apply);
Check(snapshotPlusTail == restored, "Snapshot plus tail should match full replay");
Check(restored.Placed && restored.AmountMinor == 2400, "Placed state should match history");
Expect<InvalidOperationException>(() =>
    OrderRules.AddItem(restored, 1, 100));
Check(store.Load("o-42").Revision == 3, "Rejected command should not change history");
Check(OrderRules.Restore(loaded.Events) == restored, "Replay should be deterministic");
Console.WriteLine("Event Sourcing: replay, concurrent append, revalidation and snapshot verified.");

static bool TryAppend(EventStore store, OrderEvent message)
{
    try { store.Append("o-42", 2, new[] { message }); return true; }
    catch (ConcurrencyException) { return false; }
}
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

public abstract record OrderEvent;
public sealed record Opened(string Currency) : OrderEvent;
public sealed record ItemAdded(int Quantity, long UnitPriceMinor) : OrderEvent;
public sealed record Placed(long AmountMinor) : OrderEvent;
public sealed record OrderState(bool Exists, string Currency, long AmountMinor, bool Placed, long Revision);

public static class OrderRules
{
    public static OrderState Empty => new(false, "", 0, false, 0);
    public static OrderState Restore(IEnumerable<OrderEvent> events) => events.Aggregate(Empty, Apply);
    public static OrderState Apply(OrderState state, OrderEvent message) => message switch
    {
        Opened opened => state with { Exists = true, Currency = opened.Currency,
            Revision = state.Revision + 1 },
        ItemAdded item => state with { AmountMinor = checked(state.AmountMinor +
            checked((long)item.Quantity * item.UnitPriceMinor)), Revision = state.Revision + 1 },
        Placed placed => state with { Placed = true, AmountMinor = placed.AmountMinor,
            Revision = state.Revision + 1 },
        _ => throw new InvalidOperationException("Unsupported event type")
    };

    public static OrderEvent Place(OrderState state)
    {
        if (!state.Exists || state.Placed || state.AmountMinor <= 0)
            throw new InvalidOperationException("Order cannot be placed");
        return new Placed(state.AmountMinor);
    }
    public static OrderEvent AddItem(OrderState state, int quantity, long unitPriceMinor)
    {
        if (!state.Exists || state.Placed)
            throw new InvalidOperationException("Order is not editable");
        if (quantity <= 0 || unitPriceMinor <= 0)
            throw new ArgumentOutOfRangeException(nameof(quantity));
        _ = checked(state.AmountMinor + checked((long)quantity * unitPriceMinor));
        return new ItemAdded(quantity, unitPriceMinor);
    }
}

public sealed class ConcurrencyException : Exception
{
    public ConcurrencyException() : base("Unexpected stream revision") { }
}
public sealed class EventStore
{
    private readonly object gate = new();
    private readonly Dictionary<string, OrderEvent[]> streams = new();
    public (long Revision, OrderEvent[] Events) Load(string streamId)
    {
        lock (gate)
        {
            var events = streams.GetValueOrDefault(streamId) ?? Array.Empty<OrderEvent>();
            return (events.LongLength, events.ToArray());
        }
    }
    public long Append(string streamId, long expectedRevision, IReadOnlyList<OrderEvent> events)
    {
        lock (gate)
        {
            var current = streams.GetValueOrDefault(streamId) ?? Array.Empty<OrderEvent>();
            if (current.LongLength != expectedRevision) throw new ConcurrencyException();
            if (events.Count == 0 || events.Any(x => x is null))
                throw new ArgumentException("Append requires non-null events", nameof(events));
            var next = current.Concat(events).ToArray();
            streams[streamId] = next;
            return next.LongLength;
        }
    }
}
```

Ожидаемый вывод:

```text
Event Sourcing: replay, concurrent append, revalidation and snapshot verified.
```

Порядок победы задач не определён и не проверяется. Обе заранее рассчитали событие по revision 2; атомарный Append принимает одно из них. Наблюдаемый контракт — один успех, один конфликт и одна новая запись. После конфликта показана повторная бизнес-проверка на загруженном состоянии, а не бесконечный retry старого события.

## Что именно обеспечивает store примера

Lock объединяет проверку revision и замену массива. Новый массив готовится до записи в streams, поэтому конфликт или ошибка подготовки не публикует частичный batch. Load копирует массив, а события неизменяемы; вызывающий код не может дописать историю через возвращённый массив.

В production эта граница должна обеспечиваться хранилищем: например, транзакцией с проверкой stream head и уникальностью `(stream_id, revision)`. Простой предварительный SELECT без конкурентной защиты не эквивалентен Append. Гарантии конкретного store проверяют по его контракту, а не по наличию метода с таким именем.

## Потерянный ответ после append

Этот store не реализует CommandId/EventId дедупликацию. Если Append прошёл, а клиент не получил ответ, повтор с прежней expected revision даст конфликт; по нему одному нельзя узнать, кто изменил stream. В реальном протоколе сохраняют идентификатор операции и умеют установить её результат.

Автоматически пересчитать ту же команду и применить второй раз безопасно не всегда. Например, повтор AddItem может добавить количество ещё раз. Optimistic concurrency предотвращает запись по устаревшему состоянию, но не обеспечивает идемпотентность бизнес-команды.

## Snapshots, сериализация и эффекты

Snapshot здесь — значение OrderState на известной revision; программа проверяет равенство с полным fold. Хранение snapshots, schema version и выбор последнего совместимого снимка не реализованы. Если snapshot на 2, tail начинается с 3, а не с 1.

Программа работает с типизированными событиями в памяти. Она не проверяет совместимость исторического JSON, upcasters и неизвестные поля. Для реальной эволюции нужны сохранённые fixtures старых payload и проверка десериализации и fold.

Вызова платёжного API нет намеренно: Placed фиксирует размещение заказа, не списание денег. Платёж и доставка интеграционных сообщений требуют отдельного протокола. Replay не получает доступа к сетевым адаптерам, поэтому загрузка заказа не может случайно повторить платёж.

## Подводные камни

- Считать учебный in-memory store долговечным event store.
- Игнорировать конфликт и всё равно отправлять наружу рассчитанное событие.
- Повторять AddItem после неизвестного результата без ключа операции.
- Проверять snapshot только на revision, не сравнивая бизнес-состояние.
- Добавлять новые бизнес-проверки в Apply так, что старая допустимая история перестаёт читаться.

## См. также

- [Event Sourcing: история, схемы и публикация](../../../architecture/microservices/11-event-sourcing.md).
- [CQRS: проверка проекции](10-cqrs.md).
- [Saga: проверка переходов](12-saga.md).

---

← [CQRS](10-cqrs.md) · [Оглавление раздела](README.md) · [Saga](12-saga.md) →

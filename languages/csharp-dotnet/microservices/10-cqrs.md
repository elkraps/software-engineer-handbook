[Главная](../../../README.md) → [C# и .NET](../README.md) → [Микросервисы](README.md) → CQRS: практика C#/.NET

# CQRS: практика C#/.NET

> Проверяем раздельные контракты команды и чтения, повтор команды, атомарный прогресс проектора и перестроение read model.


## Содержание

- [Контекст и границы примера](#контекст-и-границы-примера)
- [Какие сценарии проверяем](#какие-сценарии-проверяем)
- [Полная программа](#полная-программа)
- [Почему checkpoint меняется вместе с данными](#почему-checkpoint-меняется-вместе-с-данными)
- [Что заменить в реальном приложении](#что-заменить-в-реальном-приложении)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Контекст и границы примера

C# 12 / .NET 8, console project, сторонние пакеты не нужны. [Общая теория CQRS](../../../architecture/microservices/10-cqrs.md).

Программа хранит заказы как текущее состояние: Event Sourcing здесь не используется. Командная сторона создаёт заказ и запись учебного Outbox, query side ведёт отдельный OrderSummary. Они находятся в одном процессе, но чтение не обновляется до явной доставки сообщения.

Допущения: одна валюта во всём стенде, положительная сумма в minor units, авторизация вне примера; один последовательный источник с непрерывными позициями 1, 2, 3. Это не модель произвольных Kafka offsets или нескольких partitions. Команда получает стабильный CommandId от вызывающего кода.

## Какие сценарии проверяем

| Проверка | Наблюдаемое свойство |
|---|---|
| Команда записана, projector ещё не вызван | Read model временно не содержит заказ |
| Повтор команды с тем же payload | Прежний receipt, одно сообщение |
| Тот же CommandId с другим payload | Явная ошибка |
| Повтор сообщения | Состояние и checkpoint не меняются |
| Та же позиция с другим payload | Ошибка идентичности источника |
| Пропуск позиции | Ни строка, ни checkpoint не изменены |
| Полный rebuild в новой проекции | Те же строки на той же позиции |
| Недопустимая сумма | Команда отклонена |

## Полная программа

Создайте `dotnet new console --framework net8.0 -o CqrsLab`, замените Program.cs следующим кодом и выполните `dotnet run --project CqrsLab`. Проверки бросают исключение при нарушении свойства, поэтому последняя строка печатается только после их прохождения.

```csharp
var writes = new OrderCommands();
var view = new OrderQueries();
var receipt = writes.Place(new PlaceOrder("c-1", "o-42", 2400));
Check(view.Find("o-42") is null, "Projection should initially lag");
Check(writes.Place(new PlaceOrder("c-1", "o-42", 2400)) == receipt,
    "Command retry should return the original receipt");
Expect<InvalidOperationException>(() =>
    writes.Place(new PlaceOrder("c-1", "o-42", 3000)));
var events = writes.ReadOutbox();
Check(events.Length == 1, "Command retry should not create a second event");
Check(view.Apply(events[0]), "First delivery should be applied");
Check(!view.Apply(events[0]), "Duplicate should have no effect");
Check(view.Find("o-42")?.AmountMinor == 2400, "Summary should match");
Expect<InvalidOperationException>(() => view.Apply(events[0] with { AmountMinor = 3000 }));
Expect<InvalidOperationException>(() =>
    view.Apply(new OrderPlaced(3, "m-3", "o-44", 500)));
Check(view.Checkpoint == 1 && view.Find("o-44") is null,
    "Gap must not advance the checkpoint or change rows");
writes.Place(new PlaceOrder("c-2", "o-43", 700));
view.Apply(writes.ReadOutbox()[1]);
var rebuilt = new OrderQueries();
foreach (var message in writes.ReadOutbox()) rebuilt.Apply(message);
Check(rebuilt.Checkpoint == view.Checkpoint &&
    rebuilt.Find("o-42") == view.Find("o-42") &&
    rebuilt.Find("o-43") == view.Find("o-43"), "Rebuild should match live view");
Expect<ArgumentOutOfRangeException>(() =>
    writes.Place(new PlaceOrder("c-3", "o-44", 0)));
Console.WriteLine("CQRS: lag, command retry, projection duplicate, gap and rebuild verified.");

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

public sealed record PlaceOrder(string CommandId, string OrderId, long AmountMinor);
public sealed record CommandReceipt(string OrderId, long Version);
public sealed record OrderPlaced(long Position, string MessageId, string OrderId, long AmountMinor);
public sealed record OrderSummary(string Id, long AmountMinor);

public sealed class OrderCommands
{
    private readonly object gate = new();
    private readonly Dictionary<string, PlaceOrder> orders = new();
    private readonly Dictionary<string, (PlaceOrder Command, CommandReceipt Receipt)> commands = new();
    private readonly List<OrderPlaced> outbox = new();

    public CommandReceipt Place(PlaceOrder command)
    {
        lock (gate)
        {
            if (commands.TryGetValue(command.CommandId, out var previous))
            {
                if (previous.Command != command)
                    throw new InvalidOperationException("Command ID reused with different payload");
                return previous.Receipt;
            }
            if (command.AmountMinor <= 0)
                throw new ArgumentOutOfRangeException(nameof(command));
            if (orders.ContainsKey(command.OrderId))
                throw new InvalidOperationException("Order already exists");
            var receipt = new CommandReceipt(command.OrderId, 1);
            var message = new OrderPlaced(outbox.Count + 1L,
                Guid.NewGuid().ToString(), command.OrderId, command.AmountMinor);
            // One critical section models a successful local transaction.
            orders.Add(command.OrderId, command);
            commands.Add(command.CommandId, (command, receipt));
            outbox.Add(message);
            return receipt;
        }
    }

    public OrderPlaced[] ReadOutbox()
    {
        lock (gate) return outbox.ToArray();
    }
}

public sealed class OrderQueries
{
    private readonly object gate = new();
    private sealed record Projection(long Checkpoint,
        Dictionary<string, OrderSummary> Rows,
        Dictionary<long, OrderPlaced> Applied);
    private Projection state = new(0, new(), new());

    public long Checkpoint { get { lock (gate) return state.Checkpoint; } }
    public OrderSummary? Find(string id)
    {
        lock (gate) return state.Rows.GetValueOrDefault(id);
    }

    public bool Apply(OrderPlaced message)
    {
        lock (gate)
        {
            if (message.Position <= state.Checkpoint)
            {
                if (!state.Applied.TryGetValue(message.Position, out var previous) ||
                    previous != message)
                    throw new InvalidOperationException("Source position has conflicting payload");
                return false;
            }
            if (message.Position != state.Checkpoint + 1)
                throw new InvalidOperationException("Source position gap");
            if (message.AmountMinor <= 0 || state.Rows.ContainsKey(message.OrderId) ||
                state.Applied.Values.Any(x => x.MessageId == message.MessageId))
                throw new InvalidOperationException("Invalid order or reused message ID");
            var rows = new Dictionary<string, OrderSummary>(state.Rows)
            {
                [message.OrderId] = new(message.OrderId, message.AmountMinor)
            };
            var applied = new Dictionary<long, OrderPlaced>(state.Applied)
            {
                [message.Position] = message
            };
            // No visible partial mutation: rows and checkpoint change together.
            state = new Projection(message.Position, rows, applied);
            return true;
        }
    }
}
```

Ожидаемый вывод:

```text
CQRS: lag, command retry, projection duplicate, gap and rebuild verified.
```

## Почему checkpoint меняется вместе с данными

Проектор строит новые словари и публикует их вместе с checkpoint одним присваиванием под lock. Исключение до присваивания не меняет наблюдаемую проекцию. Сохранение Applied позволяет в лаборатории отличить точный повтор от другого payload на той же позиции.

Реальная БД должна фиксировать read rows и отметки обработки в одной транзакции. Атомарное присваивание ссылки в памяти не является заменой commit. Если один процесс применяет несколько partitions, нужны отдельные прогрессы и правила атомарности для выбранной модели.

## Что заменить в реальном приложении

`OrderCommands` использует lock для конкурентного доступа, но не реализует durable транзакцию и rollback при аварии. В production проверка CommandId, создание заказа и Outbox должны быть защищены транзакцией и уникальными ограничениями. Командная дедупликация обычно привязана также к caller/tenant; проверка всего payload и срок хранения являются частью контракта.

Доставка не реализована как фоновый relay: программа явно передаёт события. Durable relay, broker ack и сбой между publish и отметкой требуют [Outbox/Inbox](05-saga-outbox.md). Проверка read-your-writes здесь выражена receipt и отставанием, без HTTP endpoint или polling.

Applied и Outbox растут без очистки, словари копируются при каждом событии. Это обеспечивает простую наблюдаемую модель лаборатории, но непригодно как алгоритм большого projector. Для реального rebuild нужны источник истории, checkpoints и план переключения; очищенный Outbox может не содержать нужных событий.

## Подводные камни

- Переносить непрерывный счётчик примера на источник, где позиции имеют пропуски или отдельные partitions.
- Считать lock гарантией сохранения после restart.
- Удалять ключи повторов без учёта допустимого срока повторной доставки.
- Проверять коммерческие инварианты по OrderSummary вместо авторитетного состояния.

## См. также

- [CQRS: механика и варианты](../../../architecture/microservices/10-cqrs.md).
- [Event Sourcing: конкурентный append](11-event-sourcing.md).
- [Outbox и Inbox на EF Core](05-saga-outbox.md).

---

← [GRASP и антипаттерны](09-antipatterns.md) · [Оглавление раздела](README.md) · [Event Sourcing](11-event-sourcing.md) →

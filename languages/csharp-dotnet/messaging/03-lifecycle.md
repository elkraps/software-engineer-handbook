[Главная](../../../README.md) → [C# и .NET](../README.md) → [Брокеры в C#/.NET](README.md) → Жизненный цикл обработчика сообщений

# Жизненный цикл обработчика сообщений

> Остановка consumer должна прекратить приём новой работы, согласовать выполняющуюся и сохранить только реально завершённый прогресс.

## Содержание

- [Модель состояний](#модель-состояний)
- [Учебная ограниченная очередь](#учебная-ограниченная-очередь)
- [Связь с подтверждением](#связь-с-подтверждением)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Модель состояний

```mermaid
stateDiagram-v2
    [*] --> Running
    Running --> Draining: stop или отзыв владения
    Draining --> Stopped: работа завершена или исчерпан бюджет
    Stopped --> [*]
```

В Running принимаются сообщения в ограниченном объёме. В Draining новые задания не добавляются, существующие завершаются в пределах budget. При аварийном завершении неподтверждённое может прийти повторно. Отмена handler сама не откатывает БД и не доказывает отсутствие внешнего эффекта.

## Учебная ограниченная очередь

Самостоятельная программа .NET 8/C# 12, без брокера и сторонних пакетов. Показывает успешный drain, а не всю интеграцию BackgroundService.

```csharp
using System.Threading.Channels;

var queue = Channel.CreateBounded<int>(new BoundedChannelOptions(2)
{
    FullMode = BoundedChannelFullMode.Wait,
    SingleReader = true,
    SingleWriter = true
});
ConsumerState state = ConsumerState.Running;
Task worker = ProcessAsync(queue.Reader);
await queue.Writer.WriteAsync(1);
await queue.Writer.WriteAsync(2);
state = ConsumerState.Draining;
queue.Writer.Complete();
await worker;
state = ConsumerState.Stopped;
Console.WriteLine(state);

static async Task ProcessAsync(ChannelReader<int> reader)
{
    await foreach (int item in reader.ReadAllAsync())
        Console.WriteLine($"Processed {item}.");
}

enum ConsumerState { Running, Draining, Stopped }
```

Вывод: `Processed 1.`, `Processed 2.`, `Stopped`. При конкурентном управлении lifecycle одной переменной enum недостаточно: переходы и writers нужно согласовывать.

## Связь с подтверждением

В RabbitMQ остановка подписки и ack завершённых deliveries выполняются с учётом channel и in-flight callbacks. В Kafka rebalance ограничивает право продолжать обработку partition и коммитить позицию. Не подтверждают доставку только потому, что локальный Channel принял элемент.

Для долгих обработчиков разделяют token остановки приёма и token принудительного прекращения после drain budget. Если использовать один уже отменённый token для всех финальных операций, можно не дать сохранить завершённый прогресс.

Основания: [RabbitMQ .NET guide](https://www.rabbitmq.com/client-libraries/dotnet-api-guide), [Kafka consumer protocol](https://kafka.apache.org/41/operations/consumer-rebalance-protocol/).

## Подводные камни

- Оставлять фоновые Task без ожидания при выходе host.
- Освобождать scoped-зависимости до окончания обработчика.
- Сохранять максимальный завершённый offset при пробелах.

## См. также

- [Hosted services](../aspnet-core/09-hosted-services.md).
- [Буферы и lease](../buffers/02-memory.md).

---

← [Kafka: producer и consumer на .NET](02-kafka.md) · [Оглавление раздела](README.md)

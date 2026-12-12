[Главная](../../../README.md) → [C# и .NET](../README.md) → [Брокеры в C#/.NET](README.md) → RabbitMQ: producer и consumer на .NET

# RabbitMQ: producer и consumer на .NET

> RabbitMQ.Client 7 использует async API; publisher confirms, manual ack и срок жизни payload нужно учитывать независимо.

## Содержание

- [Версии и границы примера](#версии-и-границы-примера)
- [Самостоятельная программа](#самостоятельная-программа)
- [Подтверждения и память](#подтверждения-и-память)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Версии и границы примера

Рамка: .NET 8, C# 12, `RabbitMQ.Client` **7.1.2**, брокер RabbitMQ 4.1. Консольный проект добавляет `PackageReference` с точной версией. Это минимальный лабораторный producer/consumer, а не готовый обработчик с БД, DLQ и восстановлением соединения.

В примере `RABBITMQ_URI` содержит адрес локального стенда. Credentials не печатаются. Конфигурация quorum queue требует подходящего кластера; очередь с тем же именем и иными параметрами вызовет ошибку declaration.

## Самостоятельная программа

Запуск с аргументом `send` публикует известное сообщение; без него consumer работает до Ctrl+C.

```csharp
using System.Text;
using RabbitMQ.Client;
using RabbitMQ.Client.Events;

string uri = Environment.GetEnvironmentVariable("RABBITMQ_URI")
    ?? throw new InvalidOperationException("RABBITMQ_URI is required.");
var factory = new ConnectionFactory
{
    Uri = new Uri(uri),
    AutomaticRecoveryEnabled = false
};
await using var connection = await factory.CreateConnectionAsync();
var options = new CreateChannelOptions(
    publisherConfirmationsEnabled: true,
    publisherConfirmationTrackingEnabled: true);
await using var channel = await connection.CreateChannelAsync(options);
const string queue = "handbook.orders";
await channel.QueueDeclareAsync(queue, durable: true, exclusive: false,
    autoDelete: false, arguments: new Dictionary<string, object?>
    {
        ["x-queue-type"] = "quorum"
    });

if (args.FirstOrDefault() == "send")
{
    var properties = new BasicProperties
    {
        Persistent = true,
        MessageId = "handbook-m-17",
        ContentType = "text/plain"
    };
    await channel.BasicPublishAsync(exchange: "", routingKey: queue,
        mandatory: true, basicProperties: properties,
        body: Encoding.UTF8.GetBytes("OrderPlaced"));
    Console.WriteLine("Publication confirmed.");
    return;
}

await channel.BasicQosAsync(0, 1, global: false);
var consumer = new AsyncEventingBasicConsumer(channel);
consumer.ReceivedAsync += async (_, delivery) =>
{
    byte[] payload = delivery.Body.ToArray();
    Console.WriteLine($"Observed {payload.Length} bytes.");
    await channel.BasicAckAsync(delivery.DeliveryTag, multiple: false);
};
string tag = await channel.BasicConsumeAsync(queue, autoAck: false, consumer: consumer);
using var stop = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) => { e.Cancel = true; stop.Cancel(); };
try
{
    await Task.Delay(Timeout.Infinite, stop.Token);
}
catch (OperationCanceledException) when (stop.IsCancellationRequested)
{
    await channel.BasicCancelAsync(tag);
}
```

Успешный send печатает `Publication confirmed.`. Consumer печатает `Observed 11 bytes.`. Это наблюдение, не устойчивый бизнес-эффект: в реальном handler перед ack фиксируют Inbox и изменение БД.

## Подтверждения и память

Включены и confirmations, и tracking; awaited publish использует соответствующий механизм клиента. `mandatory` нужен для контроля отсутствия маршрута. Точные options проверяются по [CreateChannelOptions 7.1.2](https://github.com/rabbitmq/rabbitmq-dotnet-client/blob/v7.1.2/projects/RabbitMQ.Client/CreateChannelOptions.cs).

Payload callback нужно обработать или скопировать до возврата callback; сохранение `ReadOnlyMemory` само не продлевает аренду. В примере сделана копия. Нельзя делить publisher channel между конкурентными writers без координации. Источник: [официальный .NET API guide](https://www.rabbitmq.com/client-libraries/dotnet-api-guide).

## Подводные камни

- Повторять ошибочную публикацию с новым бизнес-ID.
- Включить auto-ack перед устойчивым эффектом.
- Считать BasicCancel полным drain всех уже начатых callback.

## См. также

- [Теория RabbitMQ](../../../backend/messaging/06-rabbitmq-reliability.md).
- [Жизненный цикл](03-lifecycle.md).

---

[Оглавление раздела](README.md) · [Kafka: producer и consumer на .NET](02-kafka.md) →

[Главная](../../../README.md) → [C# и .NET](../README.md) → [Брокеры в C#/.NET](README.md) → Kafka: producer и consumer на .NET

# Kafka: producer и consumer на .NET

> Confluent.Kafka связывает восстановление consumer с offsets; commit должен следовать за фактическим результатом обработки.

## Содержание

- [Версии и режим](#версии-и-режим)
- [Самостоятельная программа](#самостоятельная-программа)
- [Что здесь сознательно последовательно](#что-здесь-сознательно-последовательно)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Версии и режим

Рамка: .NET 8/C# 12, `Confluent.Kafka` **2.6.1**. Клиент использует librdkafka; новые server-side возможности Kafka 4.1 не означают поддержку всех новых group-протоколов этим клиентом. Здесь обычная consumer group и последовательная обработка.

Нужен topic `handbook.orders`, созданный на стенде заранее. `KAFKA_BOOTSTRAP_SERVERS` содержит доступные endpoints. Пример предполагает изолированный локальный стенд без настройки SASL/TLS; production credentials и защита транспорта конфигурируются отдельно.

## Самостоятельная программа

Добавить точный PackageReference. Аргумент `send` включает producer; без него consumer работает до Ctrl+C.

```csharp
using Confluent.Kafka;

string servers = Environment.GetEnvironmentVariable("KAFKA_BOOTSTRAP_SERVERS")
    ?? throw new InvalidOperationException("KAFKA_BOOTSTRAP_SERVERS is required.");
const string topic = "handbook.orders";
if (args.FirstOrDefault() == "send")
{
    using var producer = new ProducerBuilder<string, string>(new ProducerConfig
    {
        BootstrapServers = servers,
        EnableIdempotence = true,
        Acks = Acks.All
    }).Build();
    var result = await producer.ProduceAsync(topic, new Message<string, string>
    {
        Key = "o-42",
        Value = """{"messageId":"m-17","type":"OrderPlaced"}"""
    });
    Console.WriteLine($"Delivered at {result.Partition.Value}:{result.Offset.Value}.");
    return;
}

using var stop = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) => { e.Cancel = true; stop.Cancel(); };
using var consumer = new ConsumerBuilder<string, string>(new ConsumerConfig
{
    BootstrapServers = servers,
    GroupId = "handbook-inventory",
    EnableAutoCommit = false,
    EnableAutoOffsetStore = false,
    AutoOffsetReset = AutoOffsetReset.Earliest
}).Build();
consumer.Subscribe(topic);
try
{
    while (true)
    {
        var record = consumer.Consume(stop.Token);
        Console.WriteLine("Observed demonstration record.");
        consumer.Commit(record);
    }
}
catch (OperationCanceledException) when (stop.IsCancellationRequested)
{
    Console.WriteLine("Stopping consumer.");
}
finally
{
    consumer.Close();
}
```

`Commit(record)` сохраняет следующую позицию для соответствующей partition. Значение broker offset заранее неизвестно. Печать в консоль не заменяет DB commit; в бизнес-приложении перед Commit выполняют устойчивую обработку с дедупликацией.

## Что здесь сознательно последовательно

Один consumer loop исключает пробелы между параллельно завершёнными records. Commit каждого record имеет стоимость и не является оптимальным batching для любой нагрузки. Отдельно определяются budget Consume/обработки, ошибки commit при потере владения и стратегия повторного старта.

Закрытие выполняется даже при ошибке, чтобы штатно покинуть группу, когда это возможно. Ошибки публикации и commit не проглатываются. Описание механизмов клиента: [Confluent .NET overview](https://docs.confluent.io/kafka-clients/dotnet/current/overview.html); фиксированная [версия пакета 2.6.1](https://www.nuget.org/packages/Confluent.Kafka/2.6.1).

## Подводные камни

- Запустить Task на каждый record, а commit оставить в основном loop.
- Считать `Earliest` командой всегда сбрасывать существующий group offset.
- Приравнивать EnableIdempotence к exactly-once записи внешней БД.

## См. также

- [Offsets и rebalance](../../../backend/messaging/08-kafka-consumers.md).
- [Kafka transactions](../../../backend/messaging/09-kafka-transactions.md).

---

← [RabbitMQ: producer и consumer на .NET](01-rabbitmq.md) · [Оглавление раздела](README.md) · [Жизненный цикл обработчика сообщений](03-lifecycle.md) →

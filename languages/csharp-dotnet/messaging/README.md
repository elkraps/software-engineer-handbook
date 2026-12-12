[Главная](../../../README.md) → [C# и .NET](../README.md) → Брокеры в C#/.NET

# Брокеры в C#/.NET

Лабораторные клиенты RabbitMQ и Kafka, подтверждения результатов и жизненный цикл consumer.

## Порядок чтения

1. [RabbitMQ: producer и consumer на .NET](01-rabbitmq.md).
2. [Kafka: producer и consumer на .NET](02-kafka.md).
3. [Жизненный цикл обработчика сообщений](03-lifecycle.md).

## Версии и источники

Рамка: .NET 8/C# 12; RabbitMQ.Client 7.1.2, Confluent.Kafka 2.6.1. Каждый C#-блок — самостоятельная консольная программа с implicit usings и nullable. Точные PackageReference указаны в главах. Версии выбраны для воспроизводимости, не как рекомендация самых новых пакетов. Брокеры, topics, credentials, SASL/TLS и сетевые политики готовятся отдельно.

Первичные источники указаны рядом с соответствующими механизмами. Материалы сверены 12 декабря 2026 года.

## Связанные материалы

- [Общая теория](../../../backend/messaging/README.md).
- [Hosted services](../aspnet-core/09-hosted-services.md).

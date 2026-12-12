[Главная](../../README.md) → [Backend](../README.md) → Брокеры и обработка сообщений

# Брокеры и обработка сообщений

Общие механизмы асинхронного обмена и отдельные модели RabbitMQ и Kafka. Сквозной пример — обработка заказа.

## Порядок чтения

1. [Очереди, pub/sub и журнал событий](01-models.md).
2. [Доставка и подтверждения](02-delivery.md).
3. [Идемпотентность, retry и DLQ](03-consumers-retries.md).
4. [Контракты и эволюция схем](04-contracts.md).
5. [RabbitMQ: exchanges и маршрутизация](05-rabbitmq-routing.md).
6. [RabbitMQ: acknowledgements, confirms и quorum queues](06-rabbitmq-reliability.md).
7. [Kafka: partitions, репликация и хранение](07-kafka-storage.md).
8. [Kafka: consumer groups, offsets и rebalance](08-kafka-consumers.md).
9. [Kafka: идемпотентный producer и транзакции](09-kafka-transactions.md).
10. [Kafka и RabbitMQ: выбор и антипаттерны](10-comparison.md).

## Версии и источники

Рамка брокеров: RabbitMQ 4.1 и Apache Kafka 4.1; детали Kafka дополнительно сверены с документацией тега 4.1.0. Это фиксированная учебная база, а не утверждение о последних версиях.

Первичные источники указаны рядом с соответствующими механизмами. Материалы сверены 12 декабря 2026 года.

## Связанные материалы

- [Практика C#/.NET](../../languages/csharp-dotnet/messaging/README.md).
- [Saga, Outbox и Inbox](../../architecture/microservices/05-saga-outbox.md).

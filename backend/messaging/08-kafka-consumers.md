[Главная](../../README.md) → [Backend](../README.md) → [Брокеры и обработка сообщений](README.md) → Kafka: consumer groups, offsets и rebalance

# Kafka: consumer groups, offsets и rebalance

> Consumer group распределяет partitions, а offset commit определяет точку восстановления группы после сбоя.

## Содержание

- [Группы и владение](#группы-и-владение)
- [Position и committed offset](#position-и-committed-offset)
- [Rebalance](#rebalance)
- [Минимальная стратегия](#минимальная-стратегия)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Группы и владение

В обычной consumer group одна partition назначается одному consumer этой группы в данный момент. Разные группы читают независимо. При трёх partitions и пяти consumers часть consumers не получает partition; добавить процесс недостаточно для линейного роста параллелизма.

Не переносим эту модель на отдельные механизмы share groups: в серии речь о стандартном group consumption.

## Position и committed offset

Position — позиция чтения текущего consumer. Committed offset — сохранённая точка восстановления; обычно это offset следующей записи, которую нужно прочитать, а не последней обработанной. Auto offset reset применяется, когда пригодной сохранённой позиции нет, и не означает «каждый запуск читать с начала». Источник: [Kafka consumer configs](https://kafka.apache.org/41/configuration/consumer-configs/).

Для partition обработаны 40, 41 и 43, но 42 ещё выполняется. Commit 44 приведёт к пропуску 42 после перезапуска. При параллелизме фиксируют только непрерывный успешно завершённый префикс отдельно для каждой partition.

## Rebalance

Добавление, уход или потеря consumer меняет распределение. Heartbeats и допустимый интервал между вызовами poll/consume не взаимозаменяемы. Долгая бизнес-операция может нарушить liveness даже при живом процессе.

При отзыве partition прекращают новые операции по ней, определяют судьбу выполняющихся задач и сохраняют допустимый прогресс до утраты владения. После этого отложенный worker не должен коммитить как прежний владелец. Протокол rebalance и возможности клиента проверяют вместе: [Kafka 4.1 Consumer Rebalance Protocol](https://kafka.apache.org/41/operations/consumer-rebalance-protocol/).

## Минимальная стратегия

Для начала проще последовательная обработка в consumer loop с явным commit после результата. Цена — ограниченный throughput; зато граница восстановления понятна. Параллелизм вводят с очередью ограниченной ёмкости, учётом partition и contiguous completion, а не через неограниченный запуск фоновых задач.

## Подводные камни

- Коммитить самую большую завершённую позицию при наличии пробелов.
- Оставлять auto offset store, когда работа продолжается после Consume.
- Считать rebalance редким исключением вместо обычного события жизненного цикла.

## См. также

- [Kafka .NET](../../languages/csharp-dotnet/messaging/02-kafka.md).
- [Жизненный цикл](../../languages/csharp-dotnet/messaging/03-lifecycle.md).

---

← [Kafka: partitions, репликация и хранение](07-kafka-storage.md) · [Оглавление раздела](README.md) · [Kafka: идемпотентный producer и транзакции](09-kafka-transactions.md) →

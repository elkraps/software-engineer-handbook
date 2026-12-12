[Главная](../../README.md) → [Backend](../README.md) → [Брокеры и обработка сообщений](README.md) → Kafka: partitions, репликация и хранение

# Kafka: partitions, репликация и хранение

> Kafka хранит упорядоченные журналы partitions; масштабирование, репликация и сроки хранения задаются разными механизмами.

## Содержание

- [Topic и partition](#topic-и-partition)
- [Репликация и подтверждение](#репликация-и-подтверждение)
- [Retention и compaction](#retention-и-compaction)
- [Сценарий восстановления](#сценарий-восстановления)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Topic и partition

Topic состоит из partitions. Offset задаёт позицию внутри одной partition и не является глобальным номером события. Ключ записи обычно используют при выборе partition, но конкретное распределение определяется partitioner и числом partitions.

```text
orders / partition 0: [offset 0] [offset 1] [offset 2]
orders / partition 1: [offset 0] [offset 1]
```

Для одного заказа важна стабильная стратегия partitioning. Добавление partitions может изменить распределение новых записей по ключам; прежний порядок нельзя считать автоматически сохранённым между старой и новой partition.

## Репликация и подтверждение

У partition есть leader и replicas. Набор ISR описывает синхронизированные replicas. `acks=all` работает вместе с `min.insync.replicas`: при недостаточном числе ISR запись отклоняется. Число replicas, текущий ISR и требуемое число подтверждений — разные величины. Источник: [producer configs Kafka 4.1](https://kafka.apache.org/41/configuration/producer-configs/).

Для учебного кластера можно задать replication factor 3 и min ISR 2. Это проектный пример, не готовая политика для любого сервиса. Потеря подтверждения остаётся неоднозначной даже при надёжной репликации.

## Retention и compaction

Retention ограничивает хранение по времени или размеру. Commit consumer не удаляет прочитанную запись. Отставший consumer может потерять возможность replay, если нужные offsets уже удалены.

Compaction сохраняет актуальные значения по ключам согласно правилам очистки. Старые версии могут ещё находиться в журнале до выполнения cleaner; offsets не перенумеровываются. Tombstone с null value обозначает удаление ключа и также имеет срок доступности. Это не полная история изменений навсегда. Основание: [дизайн Kafka 4.1.0](https://raw.githubusercontent.com/apache/kafka/4.1.0/docs/design.html).

## Сценарий восстановления

Analytics читает журнал с позиции своей группы. После длительного простоя проверяют доступность диапазона и действующую схему. Если позиция вышла за retention, нужен согласованный reset или восстановление из снимка, а не молчаливое предположение о полном журнале.

## Подводные камни

- Обещать глобальный порядок между partitions.
- Приравнивать compaction к немедленной дедупликации.
- Использовать offset как бизнес-ID для повторно опубликованного события.

## См. также

- [Consumer groups](08-kafka-consumers.md).
- [Контракты и replay](04-contracts.md).

---

← [RabbitMQ: acknowledgements, confirms и quorum queues](06-rabbitmq-reliability.md) · [Оглавление раздела](README.md) · [Kafka: consumer groups, offsets и rebalance](08-kafka-consumers.md) →

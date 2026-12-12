[Главная](../../README.md) → [Backend](../README.md) → [Брокеры и обработка сообщений](README.md) → Kafka: идемпотентный producer и транзакции

# Kafka: идемпотентный producer и транзакции

> Идемпотентность producer ограничивает дубли его повторных отправок, а Kafka-транзакция связывает записи и offsets внутри поддерживаемой границы.

## Содержание

- [Идемпотентный producer](#идемпотентный-producer)
- [Транзакционная обработка](#транзакционная-обработка)
- [Где заканчивается exactly-once](#где-заканчивается-exactly-once)
- [Проверка сценария](#проверка-сценария)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Идемпотентный producer

Producer ID и последовательности позволяют брокеру распознавать повторы отправки. Для идемпотентного режима нужно согласовать `acks`, retry и `max.in.flight.requests.per.connection`; неподходящие явные настройки могут быть несовместимы. Фиксируют конфигурацию клиента, а не предполагают defaults другой версии. Источник: [Kafka producer configs](https://kafka.apache.org/41/configuration/producer-configs/).

Это не дедупликация произвольных одинаковых бизнес-событий: два вызова публикации одного заказа могут быть двумя корректными записями с точки зрения producer.

## Транзакционная обработка

```text
consume input
begin Kafka transaction
produce output records
send next input offsets to transaction
commit transaction
```

Читателю результата нужен `read_committed`, чтобы не видеть aborted transactional records. Устойчивый `transactional.id` и fencing отделяют старый экземпляр producer от нового. Идентификатор уникален для логического producer, но не создаётся случайно на каждую транзакцию. Основание: [дизайн Kafka](https://raw.githubusercontent.com/apache/kafka/4.1.0/docs/design.html), [transaction protocol 4.1](https://kafka.apache.org/41/operations/transaction-protocol/).

## Где заканчивается exactly-once

| Операция | Входит в Kafka transaction автоматически? |
|---|---|
| Запись в участвующие Kafka topics | При корректном transactional API |
| Передача offsets группы | При включении в ту же транзакцию |
| UPDATE внешней БД | Нет |
| HTTP-платёж | Нет |
| Отправка email | Нет |

Если consumer записывает в PostgreSQL, границу проектируют отдельно: например, бизнес-эффект и Inbox в локальной транзакции. Kafka commit после неё допускает повторную доставку, которую Inbox распознаёт. Не нужно обещать внешнему пользователю «ровно один раз» на основании одного флага producer.

## Проверка сценария

Убить процесс после публикации output, но до commit transaction. После восстановления reader с `read_committed` не должен использовать отменённый результат. Отдельно проверяют истечение транзакции, fencing старого процесса и восстановление позиции входа.

## Подводные камни

- Использовать один transactional ID для разных одновременно работающих producers.
- Считать `EnableIdempotence` транзакцией с БД.
- Включить транзакции без проверки поведения consumers результата.

## См. также

- [Границы доставки](02-delivery.md).
- [Saga и Outbox](../../architecture/microservices/05-saga-outbox.md).

---

← [Kafka: consumer groups, offsets и rebalance](08-kafka-consumers.md) · [Оглавление раздела](README.md) · [Kafka и RabbitMQ: выбор и антипаттерны](10-comparison.md) →

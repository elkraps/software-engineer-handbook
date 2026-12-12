[Главная](../../README.md) → [Backend](../README.md) → [Брокеры и обработка сообщений](README.md) → RabbitMQ: exchanges и маршрутизация

# RabbitMQ: exchanges и маршрутизация

> RabbitMQ exchange выбирает очереди по bindings; consumer читает очередь, а не exchange.

## Содержание

- [Топология AMQP 0-9-1](#топология-amqp-0-9-1)
- [Независимость подписок](#независимость-подписок)
- [Отсутствие маршрута](#отсутствие-маршрута)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Топология AMQP 0-9-1

```mermaid
flowchart LR
    P[Producer] --> E[orders topic exchange]
    E -->|order.placed| Q1[inventory queue]
    E -->|order.#| Q2[analytics queue]
    Q1 --> C1[Inventory consumers]
    Q2 --> C2[Analytics consumers]
```

| Exchange | Правило |
|---|---|
| Direct | Точное совпадение routing key с binding key |
| Topic | Шаблон: `*` — одно слово, `#` — ноль или больше слов |
| Fanout | Во все привязанные очереди, routing key не определяет выбор |
| Headers | По заданным headers и условиям binding |

Default exchange имеет пустое имя; очередь автоматически связана с ним по своему имени. Exchange сам по себе не является хранилищем очереди. Источник: [RabbitMQ exchanges 4.1](https://www.rabbitmq.com/docs/4.1/exchanges).

## Независимость подписок

Два Inventory consumers одной очереди делят работу. Для Analytics нужна отдельная очередь, если она должна получить каждое подходящее событие независимо от Inventory. Одинаковый routing key не создаёт отдельные копии для каждого consumer одной очереди.

В учебной топологии Inventory получает `order.placed`, Analytics — весь набор `order.#`. Добавление нового события не должно случайно вызвать действие consumer, который предполагал только один тип payload.

## Отсутствие маршрута

Успешное соединение не означает наличие binding. Для публикаций, которым нужен маршрут, используют `mandatory` и обрабатывают возврат; confirms контролируют другую границу. Результат «принято exchange, но не попало в очередь» должен быть виден отправителю и мониторингу.

Durable exchange и durable queue переживают перезапуск при соответствующих условиях, но отдельно задаются свойства сообщения и репликация. Одинаковое имя с несовместимыми параметрами declaration может закрыть channel; изменение топологии планируют как миграцию.

## Подводные камни

- Считать fanout копированием на каждый consumer, а не очередь.
- Подключать новый обработчик к существующей очереди ради независимой подписки.
- Создавать topology на каждом сообщении вместо контролируемой инициализации.

## См. также

- [Надёжность RabbitMQ](06-rabbitmq-reliability.md).
- [Клиент .NET](../../languages/csharp-dotnet/messaging/01-rabbitmq.md).

---

← [Контракты и эволюция схем](04-contracts.md) · [Оглавление раздела](README.md) · [RabbitMQ: acknowledgements, confirms и quorum queues](06-rabbitmq-reliability.md) →

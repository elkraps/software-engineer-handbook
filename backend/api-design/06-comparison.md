[Главная](../../README.md) → [Backend](../README.md) → [API и протоколы](README.md) → REST vs gRPC vs GraphQL vs OData — сравнение

# REST vs gRPC vs GraphQL vs OData — сравнение

> Не бывает "лучшего" протокола. Есть правильный протокол для конкретного клиента, нагрузки и команды. В реальных системах все четыре сосуществуют.

## Содержание

- [Сравнительная таблица](#сравнительная-таблица)
- [Типичные сценарии применения](#типичные-сценарии-применения)
- [Over-fetching и Under-fetching](#over-fetching-и-under-fetching)
- [Версионирование контракта](#версионирование-контракта)
- [Комбинирование протоколов](#комбинирование-протоколов)
- [Как сравнить варианты на одном сценарии](#как-сравнить-варианты-на-одном-сценарии)
- [Подводные камни при выборе](#подводные-камни-при-выборе)
- [Где здесь SOAP](#где-здесь-soap)
- [Реализация](#реализация)

## Сравнительная таблица

| Критерий | REST | gRPC | GraphQL | OData |
|----------|:----:|:----:|:-------:|:-----:|
| Транспорт | Обычно HTTP | Native gRPC обычно HTTP/2 | Зависит от транспорта | HTTP |
| Формат | По контракту | Обычно Protobuf | По транспорту, часто JSON | По версии и согласованию формата |
| Схема | Например OpenAPI | Например .proto | GraphQL schema | EDM |
| Поток данных | Возможен через выбранный механизм | Четыре формы RPC | Subscriptions и возможности реализации | Зависит от возможностей сервиса |
| HTTP кеширование | По семантике HTTP | Не обычный resource GET | Возможно для подходящего query GET | По семантике HTTP |
| Браузер | ✅ | ⚠️ gRPC-Web | ✅ | ✅ |
| Производительность | Измерять | Измерять | Измерять | Измерять |
| Выбор полей | По дизайну API | По дизайну сообщения | Selection set | $select |
| Получение связей | По дизайну API | По дизайну RPC | По схеме/resolvers | Разрешённый $expand |
| Документация | OpenAPI/Swagger | Proto + Reflection | Introspection | $metadata |
| Кривая обучения | Низкая | Средняя | Высокая | Средняя |
| N+1 риск | Низкий | Низкий | Высокий (DataLoader!) | Средний |

---

## Типичные сценарии применения

| Сценарий | Рекомендация | Почему |
|---------|-------------|--------|
| Публичный API для сторонних разработчиков | **REST** | Низкий порог входа, OpenAPI документация, HTTP-кеш |
| Internal service-to-service | **gRPC** | Производительность, типобезопасность, streaming |
| Мобильное приложение (ограниченный трафик) | **GraphQL** | Клиент запрашивает ровно нужные поля, экономия трафика |
| BFF (Backend for Frontend) | **GraphQL** | Один endpoint для web/mobile/tv с разными полями |
| BI-интеграция (Power BI, Excel) | **OData** | Автоматическое обнаружение схемы через $metadata |
| Real-time (чат, биржа, уведомления) | **gRPC streaming** | Двунаправленный стриминг, низкая латентность |
| Admin CRUD-интерфейс | **OData или REST** | Ad-hoc фильтры без нового кода |
| Event-driven микросервисы | **gRPC** (sync) + Kafka (async) | gRPC для синхронных вызовов, Kafka для событий |

---

## Over-fetching и Under-fetching

**REST:**

```
Экран профиля пользователя — нужны: имя, аватар, количество заказов.

GET /users/42
← { id, name, email, avatar, phone, address, createdAt, roles, ... }
  ↑ 80% данных не нужны (over-fetching)

Нужно ещё количество заказов:
GET /users/42/orders/count
← { count: 17 }
  ↑ второй запрос (under-fetching)
```

**GraphQL:**

```graphql
query {
    user(id: 42) {
        name
        avatar
        orders { totalCount }   # Relay connection
    }
}
← один запрос, ровно нужные поля
```

**gRPC:**

```protobuf
// A tailored response can reduce over-fetching; strict typing alone does not guarantee it
// Но нет гибкости — клиент не может выбрать поля
message UserProfileResponse {
    string name   = 1;
    string avatar = 2;
    int32  order_count = 3;
}
// Нужен отдельный метод или нужно договариваться о полях заранее
```

**OData:**

```
GET /api/users/42?$select=name,avatar&$expand=orders($count=true)
← { name, avatar, orders@odata.count: 17 }
  ↑ клиент выбирает поля через $select/$expand
```

---

## Версионирование контракта

| Протокол | Стратегия | Backward compatibility |
|----------|-----------|----------------------|
| **REST** | URL path `/v2/`, header, query param | Проверять ожидания клиентов; новые обязательные значения тоже могут ломать контракт |
| **gRPC** | Package namespace `orders.v2`, новые поля безопасны | Проверять wire/source/business compatibility; reserved для удалённых |
| **GraphQL** | Schema evolution: `@deprecated` для устаревших полей | Безопасно добавлять поля, небезопасно удалять |
| **OData** | Версия бизнес-API отдельно от OData-Version протокола | Ручная, новая EDM-модель для новой версии |

```protobuf
// gRPC: новые поля добавляются без breaking change
// Старые клиенты игнорируют неизвестные поля
message OrderResponse {
    int64 id     = 1;
    string name  = 2;
    // Добавили в v2 — старые клиенты не знают, просто игнорируют
    string email = 3;
}
```

```graphql
# GraphQL: @deprecated не удаляет поле, только помечает
type Order {
    id: ID!
    status: OrderStatus! @deprecated(reason: "Use statusV2")
    statusV2: OrderStatusV2!
}
```

---

## Комбинирование протоколов

В реальных системах протоколы сосуществуют на разных слоях:

```mermaid
graph TD
    Browser["Browser / SPA"] -->|"GraphQL"| GQL[GraphQL BFF]
    Mobile["Mobile App"] -->|"GraphQL"| GQL
    BI["Power BI / Excel"] -->|"OData"| OD[OData API]
    External["External Partners"] -->|"REST + OpenAPI"| REST[REST API]

    GQL -->|"gRPC"| OS[Order Service]
    GQL -->|"gRPC"| CS[Customer Service]
    OD  -->|"gRPC"| OS
    REST -->|"gRPC"| OS

    OS -->|"Kafka events"| BUS[Message Bus]
    CS -->|"Kafka events"| BUS
    BUS --> AN[Analytics Service]
```

**GraphQL как BFF (Backend for Frontend):**
- Клиенты (web, mobile) работают с GraphQL
- GraphQL BFF вызывает downstream gRPC сервисы
- Один endpoint для разных клиентов с разными потребностями в полях

**REST для публичного API + gRPC внутри:**
- Внешние клиенты: REST, OpenAPI документация, HTTP-кеш
- Внутренние сервисы: gRPC, protobuf, streaming

---

## Как сравнить варианты на одном сценарии

Для экрана заказа зафиксируй нужные поля, допустимую свежесть, потребителей и ограничения доступа. Затем измерь число сетевых обращений, запросы к БД и объём ответа. Один GraphQL-запрос может выполнить много SQL; один хорошо спроектированный HTTP endpoint может вернуть экран целиком.

Проверь также потерю ответа, совместное существование версий и поддержку инструментами команды. Native gRPC и gRPC-Web имеют разные ограничения клиента. REST, GraphQL и OData не являются рейтингом «медленный → быстрый»: итог определяется контрактом и реализацией. [Инструменты .NET](../../languages/csharp-dotnet/api/07-comparison.md#дерево-выбора-протокола).

## Подводные камни при выборе

**GraphQL не убивает N+1 автоматически.** Неправильно настроенный GraphQL хуже чем REST — DataLoader нужно писать и регистрировать вручную для каждой связи. Без DataLoader 100 заказов = 101 запрос к БД.

**gRPC не работает из браузера напрямую.** Нужен gRPC-Web middleware или API Gateway. Если браузер — первый клиент, стоимость инфраструктуры gRPC возрастает.

**REST с версионированием накапливает legacy.** Через 3 года — `/v1`, `/v2`, `/v3` с похожей логикой. gRPC с `reserved` полями и protobuf backward compatibility держит один endpoint дольше.

**Выбор GraphQL без анализа загрузки:** N+1 возможен, но DataLoader не обязателен для каждого resolver. Предварительная projection или пакетный источник могут уже решать задачу. Измеряй число обращений и объём данных.

## Где здесь SOAP

Если партнёр предоставляет WSDL/SOAP-контракт, сначала оцени совместимость его binding, схем и security policy с клиентским стеком. Замена SOAP на REST только со своей стороны не меняет контракт партнёра. Для нового API выбор зависит от требуемых возможностей и стоимости сопровождения: [SOAP, WSDL, Fault и WS-Security](07-soap.md).

## Реализация

[Примеры на C#/.NET](../../languages/csharp-dotnet/api/07-comparison.md).

---

← [OData](05-odata.md) · [Оглавление раздела](README.md) · [SOAP](07-soap.md) →

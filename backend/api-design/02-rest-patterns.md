[Главная](../../README.md) → [Backend](../README.md) → [API и протоколы](README.md) → REST: версионирование, пагинация, ошибки

# REST: версионирование, пагинация, ошибки

> Паттерны, без которых любой REST API разваливается в production: обратная совместимость, стабильная пагинация, единый формат ошибок и HTTP-кеширование.

## Содержание

- [Протокольный контракт](#протокольный-контракт)
- [Версионирование API](#версионирование-api)
- [Статус-коды HTTP](#статус-коды-http)
- [Пагинация: offset vs cursor](#пагинация-offset-vs-cursor)
- [Content Negotiation](#content-negotiation)
- [Problem Details — RFC 9457](#problem-details--rfc-9457)
- [ETag и условные запросы](#etag-и-условные-запросы)
- [Разбор конкурентного изменения и страницы данных](#разбор-конкурентного-изменения-и-страницы-данных)
- [Idempotency-Key](#idempotency-key)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)
- [Реализация](#реализация)

## Протокольный контракт

Версионирование определяется контрактом клиентов, а не библиотекой сервера. Cursor-пагинация требует стабильной сортировки и уникального дополнительного ключа. Для условной записи клиент отправляет If-Match, сервер атомарно проверяет версию и обновляет ресурс. Idempotency-Key связывай с операцией и содержимым запроса; конкурентные повторы и срок хранения результата должны иметь определённую семантику.

## Версионирование API

Версионирование нужно для обратной совместимости при изменении контракта. Три основных стратегии:

```mermaid
graph TD
    V[Версионирование API]
    V --> U["URL Path\nGET /api/v2/orders"]
    V --> Q["Query Parameter\nGET /api/orders?api-version=2.0"]
    V --> H["Header\nAPI-Version: 2.0"]
```

**URL Path — самая распространённая:**

```
GET /api/v1/orders
GET /api/v2/orders
```

✅ Очевидно, легко тестировать в браузере, корректно кешируется.
❌ Один ресурс — разные URI (формально нарушает REST).

**Query Parameter:**

```
GET /api/orders?api-version=2.0
```

✅ URI ресурса не меняется.
❌ Легко забыть, сложнее роутить на уровне nginx/gateway.

**Header (Accept или кастомный):**

```
GET /api/orders
Accept: application/vnd.myapi.v2+json
API-Version: 2.0
```

✅ «Чистые» URL.
❌ Нельзя протестировать из браузера напрямую, сложнее документировать.

---

## Статус-коды HTTP

Правильные коды — часть контракта. Их нарушение ломает кеширование, мониторинг и интеграции.

| Код | Название | Когда использовать |
|-----|----------|-------------------|
| **200** | OK | GET успешен; PUT/PATCH с телом ответа |
| **201** | Created | POST создал ресурс; добавить `Location: /orders/42` |
| **204** | No Content | DELETE успешен; PUT/PATCH без тела ответа |
| **400** | Bad Request | Невалидные данные запроса, ошибки валидации |
| **401** | Unauthorized | Не аутентифицирован (нет токена / токен невалиден) |
| **403** | Forbidden | Аутентифицирован, но нет прав на ресурс |
| **404** | Not Found | Ресурс не существует |
| **409** | Conflict | Конфликт состояния (дублирующий email, оптимистичная блокировка) |
| **410** | Gone | Ресурс существовал, но удалён навсегда |
| **422** | Unprocessable Entity | Синтаксис верен, но семантически некорректно |
| **429** | Too Many Requests | Rate limiting (добавить `Retry-After` заголовок) |
| **500** | Internal Server Error | Непредвиденная ошибка сервера |
| **503** | Service Unavailable | Сервис временно недоступен (добавить `Retry-After`) |

```
# Ошибка: всегда 200, ошибка в теле
POST /orders → 200 OK { "error": "Customer not found" }

# Правильно
POST /orders → 404 Not Found + Problem Details body
```

---

## Пагинация: offset vs cursor

### Offset-based

```
GET /orders?page=3&pageSize=20
GET /orders?offset=40&limit=20
```

```json
{
  "data": [...],
  "pagination": {
    "total": 1000,
    "page": 3,
    "pageSize": 20,
    "totalPages": 50
  }
}
```

✅ Произвольный переход на страницу.
❌ `COUNT(*)` на больших таблицах — дорого.
❌ При вставке/удалении между запросами — пропуски и дубли.

### Cursor-based (keyset pagination)

```
GET /orders?limit=20
← { "data": [...], "cursor": "eyJpZCI6NDJ9", "hasMore": true }

GET /orders?limit=20&cursor=eyJpZCI6NDJ9
← следующая страница
```

В простом примере курсор кодирует последний идентификатор; в общем случае он содержит позицию по всем ключам сортировки и нужный контекст запроса. Base64 не является защитой данных. В SQL транслируется в `WHERE id > :last_id ORDER BY id LIMIT 20`.

✅ Продолжение стабильного упорядочения; изменение ключей сортировки всё ещё может менять состав страниц.
✅ Нет дорогого `COUNT(*)`.
✅ Нет пропуска всех предыдущих строк через OFFSET при подходящем индексе; стоимость зависит от плана и числа возвращаемых строк.
❌ Нельзя перейти на произвольную страницу.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API

    C->>A: GET /orders?limit=20
    A-->>C: { data:[...20 items], cursor:"abc", hasMore:true }

    C->>A: GET /orders?limit=20&cursor=abc
    A-->>C: { data:[...20 items], cursor:"xyz", hasMore:true }

    C->>A: GET /orders?limit=20&cursor=xyz
    A-->>C: { data:[...5 items], cursor:null, hasMore:false }
```

---

## Content Negotiation

Клиент указывает предпочтительный формат через `Accept`, сервер отвечает в нём и указывает `Content-Type`.

```
GET /orders/42
Accept: application/json         → JSON response
Accept: application/xml          → XML response
Accept: text/csv                 → CSV response
Accept: application/vnd.myapi.v2+json  → vendor MIME type
```

```
1. Accept: application/xml
2. ActionResult<T> → ObjectResult с Value = объект
3. OutputFormatterSelector итерирует зарегистрированные форматтеры
4. Проверяет CanWriteType() и CanWriteResult()
5. Выбирает первый подходящий
6. Если не найден и ReturnHttpNotAcceptable = true → 406 Not Acceptable
```

---

## Problem Details — RFC 9457

Стандартный формат ошибок по RFC 9457, заменившему RFC 7807. Поля type/title/status/detail/instance имеют определённый смысл; расширения вроде errors — часть контракта данного API.

```json
{
  "type": "https://api.example.com/errors/validation-failed",
  "title": "Validation Failed",
  "status": 422,
  "detail": "Field 'email' is not a valid email address",
  "instance": "/orders",
  "traceId": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01",
  "errors": {
    "email": ["Not a valid email address"],
    "quantity": ["Must be greater than 0"]
  }
}
```

---

## ETag и условные запросы

ETag — хеш или версия ресурса. Позволяет избежать передачи тела при отсутствии изменений (304 Not Modified).

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server

    C->>S: GET /orders/42
    S-->>C: 200 OK + ETag: "v5" + body

    Note over C: Кеширует ETag

    C->>S: GET /orders/42\nIf-None-Match: "v5"
    S-->>C: 304 Not Modified (без тела!)

    Note over C: Использует кешированные данные

    C->>S: PATCH /orders/42\nIf-Match: "v5"\n{ "status": "confirmed" }
    S-->>C: 200 OK + ETag: "v6" + body
    Note over S: Если версия уже v6 — 412 Precondition Failed
```

---

## Разбор конкурентного изменения и страницы данных

Два редактора прочитали версию v5. Первый обновил заказ и получил v6. Запрос второго с If-Match v5 должен завершиться 412, не перезаписав новые данные. Сравнение версии и запись выполняются атомарно в хранилище; предварительный GET и отдельный UPDATE без условия версии оставляют гонку. [Фрагмент .NET и его границы](../../languages/csharp-dotnet/api/01-rest-patterns.md#etag-и-условные-запросы).

Для cursor-пагинации сортировка по времени должна иметь уникальный дополнительный ключ: `(createdAt, id)`. Курсор продолжает выбранное упорядочение с тем же фильтром и правами доступа. Это не snapshot автоматически: удаления и изменения данных между страницами требуют отдельно оговорённых ожиданий. Непрозрачный курсор не заменяет проверку прав.

## Idempotency-Key

Позволяет определить безопасный повтор POST при серверном учёте операции; одного ключа и кеширования тела ответа недостаточно.

---

## Подводные камни

**Версионирование откладывают до первого breaking change** — и тогда спешно переделывают всё. Версионирование нужно закладывать с первого endpoint'а, даже если пока одна версия.

**Стоимость total:** точный COUNT может быть дорогим; измерь запрос и реши, нужен ли он контракту. Приблизительное число допустимо только с явным обозначением приблизительности.

**ETag должен валидировать именно представление.** Версия строки подходит только если все изменения представления отражаются в ней; связанные данные и варианты сериализации могут требовать другого валидатора. Для If-Match используется strong comparison.

**Problem Details и 500.** Никогда не включать внутренние детали исключения в `detail` в production — утечка информации. Только в Development среде. В production — только `traceId` для корреляции с логами.

**Гонка одинаковых ключей:** две проверки кеша могут одновременно увидеть отсутствие записи. Нужна атомарная регистрация операции и согласование с её эффектом. Redis-lock с истекающим lease сам по себе не делает SQL-запись и внешний платёж одной транзакцией.

---

## См. также

- [01-rest-design.md](01-rest-design.md) — принципы REST, URL дизайн, HTTP методы
- [06-comparison.md](06-comparison.md) — REST vs GraphQL по over/under-fetching

## Реализация

[Примеры на C#/.NET](../../languages/csharp-dotnet/api/01-rest-patterns.md).

---

← [REST: дизайн ресурсов и ограничения](01-rest-design.md) · [Оглавление раздела](README.md) · [gRPC: Protocol Buffers](03-grpc-protobuf.md) →

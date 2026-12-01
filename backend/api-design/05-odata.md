[Главная](../../README.md) → [Backend](../README.md) → [API и протоколы](README.md) → OData

# OData

> OData даёт стандартные способы запроса данных; допустимые поля, операции и стоимость определяет сервер.

## Содержание

- [Безопасность запросов](#безопасность-запросов)
- [Что такое OData и когда использовать](#что-такое-odata-и-когда-использовать)
- [Query Options](#query-options)
- [EDM и метаданные](#edm-и-метаданные)
- [Сценарий: доступ к заказам своего клиента](#сценарий-доступ-к-заказам-своего-клиента)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)
- [Реализация](#реализация)

## Безопасность запросов

Разрешай только предусмотренные контрактом поля и операции. Ограничивай размер страницы, глубину раскрытия связей и стоимость запросов. Условия авторизации и принадлежности данных должны применяться независимо от пользовательского фильтра. Метаданные описывают модель; чтение и изменение данных всё равно требуют проверки прав и бизнес-инвариантов.

## Что такое OData и когда использовать

OData (Open Data Protocol) — стандарт OASIS для REST API с гибкой системой запросов прямо в URL. Клиент фильтрует, сортирует, выбирает поля и раскрывает связи — без написания новых endpoint'ов на сервере.

Разработан Microsoft, используется в: Microsoft 365 API, Azure DevOps, Dynamics 365, Power BI.

**Когда OData оправдан:**

| Сценарий | Почему OData |
|---------|-------------|
| BI-интеграция (Power BI, Excel) | Читают `$metadata` автоматически, строят запросы сами |
| Административные интерфейсы | Ad-hoc фильтры без деплоя нового кода |
| Партнёрские интеграции | Клиент строит нужные ему запросы |

**Когда OData избыточен:**

| Сценарий | Почему не OData |
|---------|----------------|
| Нагрузка с жёстким бюджетом запроса | Оцени допустимые выражения и планы до выбора |
| Публичный API с фиксированным контрактом | REST + OpenAPI проще и безопаснее |
| Mobile API | Сравни сложность запросов, размер результата и поддержку клиента |

---

## Query Options

OData v4 системные опции запроса — добавляются к URL через `$` префикс.

### $select — выбрать поля

```
GET /api/orders?$select=id,status,total

→ SELECT id, status, total FROM orders
```

### $filter — фильтрация

```
GET /api/orders?$filter=status eq 'Confirmed'
GET /api/orders?$filter=total gt 1000 and status ne 'Cancelled'
GET /api/orders?$filter=contains(customer/name, 'Alice')
GET /api/orders?$filter=createdAt ge 2024-01-01T00:00:00Z
GET /api/orders?$filter=items/any(i: i/price gt 100)
GET /api/orders?$filter=id in (1, 2, 3, 4)
```

Операторы: `eq ne gt ge lt le and or not in`
Функции строк: `contains startswith endswith length toupper tolower`
Функции дат: `year month day hour minute second`
Коллекции: `any(x: condition)`, `all(x: condition)`

### $orderby — сортировка

```
GET /api/orders?$orderby=total desc,createdAt asc
```

### $top и $skip — пагинация

```
GET /api/orders?$top=20&$skip=40    ← страница 3 с размером 20
```

### $expand — раскрыть связанные сущности (аналог JOIN)

```
GET /api/orders?$expand=customer,items($expand=product)

→ JOIN customers
→ JOIN order_items JOIN products
```

Вложенный expand с выбором полей:

```
GET /api/orders?$expand=customer($select=name,email)
```

### $count — количество записей

```
GET /api/orders?$count=true

→ { "@odata.count": 1000, "value": [...] }
```

### $search — полнотекстовый поиск

```
GET /api/orders?$search="express delivery"
```

### Комбинация опций

```
GET /api/orders
    ?$filter=status eq 'Pending'
    &$select=id,total
    &$expand=customer($select=name,email)
    &$orderby=total desc
    &$top=10
    &$count=true
```

Эквивалентный SQL:

```sql
SELECT o.id, o.total, c.name, c.email
FROM orders o
JOIN customers c ON c.id = o.customer_id
WHERE o.status = 'Pending'
ORDER BY o.total DESC
LIMIT 10;
-- + отдельный COUNT(*)
```

---

## EDM и метаданные

Functions описывают операции без побочных эффектов, Actions — операции, которые могут менять состояние. Их параметры и доступность определяются контрактом, а реализация зависит от сервера.

**EDM (Entity Data Model)** — описание схемы данных для OData. Определяет типы, связи, ключи.

**Метаданные доступны по URL:**

```
GET /api/$metadata
→ XML CSDL документ (Common Schema Definition Language)
```

Power BI и Excel используют `$metadata` для автоматического обнаружения структуры — подключаются к OData источнику и сами строят нужные запросы.

```
GET /api/
→ { "@odata.context": "$metadata", "value": [
    { "name": "Orders",    "kind": "EntitySet", "url": "Orders" },
    { "name": "Customers", "kind": "EntitySet", "url": "Customers" }
]}
```

---

## Сценарий: доступ к заказам своего клиента

Пусть пользователь добавил `$filter=total gt 1000`. Сервер сначала ограничивает доступ разрешёнными заказами и только затем применяет разрешённые клиентские опции. Пользователь не должен убрать условие принадлежности через query string или `$expand`.

Сортировка страницы требует стабильного ключа, `$top` — ограниченного значения, а раскрытие связей — ограничения глубины и объёма. `$metadata` описывает модель, но не даёт права видеть все описанные поля. [EnableQuery и ограничения .NET](../../languages/csharp-dotnet/api/06-odata.md#как-enablequery-транслирует-в-sql).

OData-Version указывает версию самого протокола. Это не замена версии бизнес-схемы API: `/v2` и 4.01 отвечают на разные вопросы.

## Подводные камни

**Стоимость фильтра зависит от provider и СУБД.** OData-выражение не гарантирует конкретный SQL или план. Проверь перевод, индекс и объём результата; GIN/tsvector относятся к PostgreSQL, а не являются универсальным требованием OData.

**OData версионирование.** При изменении схемы (добавление/удаление полей) старые клиенты могут сломаться. Версионируй через URL prefix: `/api/v1/orders`, `/api/v2/orders` — каждая версия регистрирует свою EDM модель.

---

## См. также

- [01-rest-design.md](01-rest-design.md) — OData строится поверх REST
- [06-comparison.md](06-comparison.md) — OData vs GraphQL: ad-hoc запросы, аудитория

## Реализация

[Примеры на C#/.NET](../../languages/csharp-dotnet/api/06-odata.md).

---

← [GraphQL: схема, типы, execution pipeline](04-graphql-schema.md) · [Оглавление раздела](README.md) · [REST vs gRPC vs GraphQL vs OData — сравнение](06-comparison.md) →

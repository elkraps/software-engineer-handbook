[Главная](../../README.md) → [Backend](../README.md) → [API и протоколы](README.md) → GraphQL: схема, типы, execution pipeline

# GraphQL: схема, типы, execution pipeline

> GraphQL — это язык запросов, а не протокол. Клиент описывает нужные поля — сервер возвращает ровно их. Понять execution pipeline значит понять, откуда берётся N+1 и почему DataLoader нужен.

## Содержание

- [Проблемы REST, которые решает GraphQL](#проблемы-rest-которые-решает-graphql)
- [Schema Definition Language](#schema-definition-language)
- [Система типов](#система-типов)
- [Query, Mutation, Subscription](#query-mutation-subscription)
- [Execution Pipeline](#execution-pipeline)
- [Resolvers под капотом](#resolvers-под-капотом)
- [Разбор ошибки и загрузки связанных данных](#разбор-ошибки-и-загрузки-связанных-данных)
- [Подводные камни](#подводные-камни)
- [Реализация](#реализация)

## Проблемы REST, которые решает GraphQL

**Over-fetching** — REST возвращает полный объект, клиенту нужны 2 поля:

```
GET /orders/42
← { id, status, total, customerId, createdAt, updatedAt, address, notes, ... }
Мобильное приложение использует: id, status, total
```

**Under-fetching** — для одного экрана нужно N запросов:

```
GET /orders/42          ← заказ
GET /customers/1        ← покупатель (из заказа)
GET /orders/42/items    ← товары
GET /products/10        ← данные товара (из items)
```

**GraphQL решает оба:**

```graphql
query {
    order(id: 42) {
        id
        status
        total
        customer { name email }
        items {
            quantity
            product { name sku }
        }
    }
}
```

Один запрос — ровно нужные поля — все связанные данные.

---

## Schema Definition Language

Schema — единственный источник правды. Описывает все типы, запросы и мутации.

```graphql
# Скалярные типы: Int, Float, String, Boolean, ID
# ! = Non-null (обязательное поле)

type Order {
    id:        ID!
    customer:  Customer!
    status:    OrderStatus!
    items:     [OrderItem!]!   # Non-null массив non-null элементов
    total:     Float!
    createdAt: String!
    notes:     String          # nullable — может отсутствовать
}

type Customer {
    id:     ID!
    name:   String!
    email:  String!
    orders(first: Int, after: String): OrderConnection!
}

type OrderItem {
    product:  Product!
    quantity: Int!
    price:    Float!
}

type Product {
    id:   ID!
    name: String!
    sku:  String!
}

enum OrderStatus {
    PENDING
    CONFIRMED
    SHIPPED
    CANCELLED
}

# Input types — только для аргументов (нельзя использовать обычные types)
input CreateOrderInput {
    customerId: ID!
    items: [OrderItemInput!]!
}

input OrderItemInput {
    productId: ID!
    quantity:  Int!
}

# Точки входа
type Query {
    order(id: ID!): Order          # nullable — может вернуть null если не найден
    orders(
        first:  Int
        after:  String
        status: OrderStatus
    ): OrderConnection!
    customer(id: ID!): Customer
}

type Mutation {
    createOrder(input: CreateOrderInput!): Order!
    cancelOrder(id: ID!): Order!
}

type Subscription {
    orderStatusChanged(orderId: ID!): Order!
}

# Relay-style пагинация
type OrderConnection {
    edges:    [OrderEdge!]!
    pageInfo: PageInfo!
    totalCount: Int!
}

type OrderEdge {
    node:   Order!
    cursor: String!
}

type PageInfo {
    hasNextPage:     Boolean!
    hasPreviousPage: Boolean!
    startCursor:     String
    endCursor:       String
}
```

---

## Система типов

```mermaid
graph TD
    Types["GraphQL Types"]
    Types --> Scalar["Scalar\nInt, Float, String, Boolean, ID"]
    Types --> Enum["Enum\nперечисление значений"]
    Types --> Object["Object Type\nнаборы полей с resolvers"]
    Types --> Interface["Interface\nобщий контракт для Object Types"]
    Types --> Union["Union\nодно из нескольких Object Types"]
    Types --> Input["Input Type\nтолько для аргументов мутаций"]
```

**Interface** — несколько типов реализуют общий контракт:

```graphql
interface Node {
    id: ID!
}

type Order    implements Node { id: ID!  status: OrderStatus! }
type Customer implements Node { id: ID!  name: String! }

query {
    node(id: "42") {
        id  # доступно через interface
        ... on Order    { status }  # inline fragment
        ... on Customer { name }
    }
}
```

**Union** — поле может быть одним из нескольких типов:

```graphql
union SearchResult = Order | Customer | Product

type Query {
    search(query: String!): [SearchResult!]!
}

query {
    search(query: "Alice") {
        ... on Order    { id status }
        ... on Customer { name email }
        ... on Product  { name sku }
    }
}
```

---

## Query, Mutation, Subscription

**Query — чтение, поля верхнего уровня выполняются параллельно:**

```graphql
# Именованный query с переменными
query GetOrderDetails($id: ID!) {
    order(id: $id) {
        id
        status
        customer { name email }
        items {
            quantity
            product { name sku }
        }
    }
}
```

**Fragments — переиспользуемые наборы полей:**

```graphql
fragment OrderSummary on Order {
    id
    status
    total
    createdAt
}

query GetOrders {
    orders(first: 10) {
        edges {
            node {
                ...OrderSummary         # раскрывается как inline
                customer { name }
            }
        }
    }
}
```

**Mutation — изменение данных, выполняются строго последовательно:**

```graphql
mutation CreateAndConfirm($input: CreateOrderInput!) {
    createOrder(input: $input) {
        id
        status
    }
    # Если несколько мутаций — вторая начнётся после завершения первой
}
```

Переменные передаются отдельно от запроса:

```json
{
  "input": {
    "customerId": "1",
    "items": [{ "productId": "10", "quantity": 2 }]
  }
}
```

**Subscription — real-time через WebSocket:**

```graphql
subscription OnOrderUpdate($orderId: ID!) {
    orderStatusChanged(orderId: $orderId) {
        id
        status
    }
}
```

GraphQL Subscriptions работают поверх WebSocket (`graphql-ws` протокол) или Server-Sent Events.

---

## Execution Pipeline

```mermaid
graph TD
    Req["HTTP POST /graphql\n{query, variables, operationName}"]
    Req --> P["1. Parse\nТекст → AST"]
    P --> V["2. Validate\nAST против Schema"]
    V --> E["3. Execute\nResolution"]
    E --> R["4. Response\n{data, errors}"]

    V --> VE["ValidationError\nесли поле не существует\nили тип неверен"]
    E --> PR["Partial Response\ndata + errors вместе"]
```

**Parse:** текст GraphQL запроса парсируется в AST (Abstract Syntax Tree). Стоимость зависит от запроса и реализации; кеширование разобранных документов — отдельная оптимизация.

**Validate:** AST проверяется против схемы:
- Все запрошенные поля существуют?
- Типы аргументов совпадают?
- Нет циклических фрагментов?
- Дополнительные server-policy проверки: разрешённая глубина/стоимость (это не универсальное встроенное правило GraphQL-валидации).

**Execute:** обход AST и вызов resolvers.

**Partial Response:** GraphQL разрешает возвращать частичный ответ при ошибках в отдельных полях:

```json
{
  "data": {
    "order": {
      "id": "42",
      "customer": null,
      "items": [...]
    }
  },
  "errors": [
    {
      "message": "Customer not found",
      "path": ["order", "customer"],
      "locations": [{ "line": 4, "column": 5 }]
    }
  ]
}
```

---

## Resolvers под капотом

Каждое поле в схеме имеет **resolver** — функцию, возвращающую значение. Если resolver не определён явно, используется **default resolver**: читает свойство объекта с тем же именем.

```mermaid
graph TD
    Q["Query.order(id: 42)"] --> R1["Resolver: Order"]
    R1 -->|"Order object"| F1["Order.id\n(default: order.id)"]
    R1 -->|"Order object"| F2["Order.status\n(default: order.status)"]
    R1 -->|"Order object (parent)"| F3["Order.customer\n(resolver: load Customer by order.customerId)"]
    R1 -->|"Order object (parent)"| F4["Order.items\n(resolver: load Items by order.id)"]
    F3 -->|"Customer object"| F5["Customer.name\n(default)"]
    F4 -->|"each Item"| F6["Item.product\n(resolver: load Product by item.productId)"]
```

**Порядок выполнения:**
1. Поля верхнего уровня (`Query.order`, `Query.customer`) — могут исполняться независимо, в том числе параллельно
2. Вложенные поля одного объекта — могут исполняться независимо, в том числе параллельно
3. Resolver вложенного поля вызывается **после** резолвинга родителя
4. Мутации верхнего уровня — **строго последовательно**

**Resolver получает:** `parent` (результат родительского resolver), `args` (аргументы поля), `context` (shared контекст — DI, пользователь), `info` (AST узел поля).

**Без оптимизации 100 заказов с покупателями = N+1:**

```
Resolver Order.customer вызывается для каждого из 100 заказов
→ 100 SELECT * FROM customers WHERE id = ?
```

---

## Разбор ошибки и загрузки связанных данных

Экран запрашивает order и customer. Если customer nullable и его resolver завершился ошибкой, возможны частичные data и запись в errors с path. Если поле Non-Null, ошибка поднимается до ближайшей допускающей null границы; на корне результат data может стать null. Клиент должен разбирать тело и различать ошибку запроса от ошибки выполнения, а не считать любой HTTP 200 полным успехом.

Список из десяти заказов не обязан порождать десять SQL-запросов за покупателями. Можно заранее сформировать projection или собрать ключи через DataLoader. Выбор определяется способом получения данных. Ограничь batch и область кеша, проверь авторизацию для каждого доступного объекта. [Batching в .NET](../../languages/csharp-dotnet/api/05-graphql-hotchocolate.md#dataloader-batching-и-deduplication).

## Подводные камни

Ограничивай стоимость, глубину и объём результата, учитывая схему авторизации. Batching объединяет загрузки, а кеш DataLoader обычно ограничивают одним запросом, чтобы не смешивать данные разных пользователей.

**Query complexity — защита от DoS.** Клиент может отправить запрос с чрезмерной вложенностью и стоимостью:

```graphql
{ orders { customer { orders { customer { orders { ... } } } } } }
```

**Кеширование зависит от транспорта и контракта.** GraphQL query может обслуживаться через GET, если сервер это поддерживает; mutation через GET недопустима. HTTP-кеширование требует корректного ключа, политики и учёта авторизации. Request-scoped DataLoader — отдельный механизм, не HTTP-кеш.

**Nullable vs Non-null и ошибки.** Если поле `customer: Customer!` (non-null) и resolver бросает исключение — GraphQL nullifies всё дерево до ближайшего nullable родителя. При неправильной разметке nullable/non-null — целые секции данных пропадают.

---

## Реализация

[Примеры на C#/.NET](../../languages/csharp-dotnet/api/04-graphql-schema.md).

---

← [gRPC: Protocol Buffers](03-grpc-protobuf.md) · [Оглавление раздела](README.md) · [OData](05-odata.md) →

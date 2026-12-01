[Главная](../../../README.md) → [C#/.NET](../README.md) → [API и протоколы в C#/.NET](README.md) → GraphQL: схема, типы, execution pipeline: практика C#/.NET

# GraphQL: схема, типы, execution pipeline: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../backend/api-design/04-graphql-schema.md).

[Общая теория](../../../backend/api-design/04-graphql-schema.md) · [Раздел](README.md)

Примеры реализации и особенности платформы. Фрагменты иллюстрируют механизмы; используемые версии и ограничения сохранены из исходных материалов.

## Содержание

- [От nullable модели к контракту](#от-nullable-модели-к-контракту)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## От nullable модели к контракту

В C# включение nullable reference types помогает явно выразить неизвестного покупателя, но типы приложения не заменяют проверку фактической GraphQL schema:

```csharp
public sealed record OrderView(string Id, string? CustomerName);
```

Если customerName допускает null по бизнес-смыслу, схема и клиент должны учитывать этот исход. Если же поле Non-Null, resolver не вправе молча вернуть null: действует распространение ошибки до nullable-границы. Получение schema/introspection и тест частичного ответа проверяют реальную конфигурацию сервера.

Правила автоматического вывода типов и naming зависят от версии HotChocolate и явной настройки. Для рабочего resolver см. [практическую главу](05-graphql-hotchocolate.md#code-first-типы-и-resolvers); этот record не является готовым GraphQL-сервером.

## Подводные камни

**Introspection в production.** `__schema` и `__type` запросы раскрывают всю схему. Злоумышленник может получить карту всех ваших типов и связей. Отключай в production:

```csharp
// HotChocolate
builder.Services.AddGraphQLServer()
    .ModifyRequestOptions(opt =>
        opt.EnableSchemaIntrospection =
            builder.Environment.IsDevelopment());
```

**Query complexity — защита от DoS.** Клиент может отправить запрос с чрезмерной вложенностью и стоимостью:
```graphql
{ orders { customer { orders { customer { orders { ... } } } } } }
```

Нужно ограничение глубины и сложности:
```csharp
.AddMaxExecutionDepthRule(10)
.AddDocumentComplexityAnalyzer(maxAllowedComplexity: 1000)
```

**Кеширование зависит от транспорта и контракта.** GraphQL query может обслуживаться через GET, если сервер это поддерживает; mutation через GET недопустима. HTTP-кеширование требует корректного ключа, политики и учёта авторизации. Request-scoped DataLoader — отдельный механизм, не HTTP-кеш.

**Nullable vs Non-null и ошибки.** Если поле `customer: Customer!` (non-null) и resolver бросает исключение — GraphQL nullifies всё дерево до ближайшего nullable родителя. При неправильной разметке nullable/non-null — целые секции данных пропадают.

---

## См. также

- [05-graphql-hotchocolate.md](05-graphql-hotchocolate.md) — N+1 + DataLoader, HotChocolate, пагинация, subscriptions
- [07-comparison.md](07-comparison.md) — когда GraphQL vs REST vs gRPC

---

← [gRPC в .NET: стриминг, Interceptors, gRPC-Web](03-grpc-dotnet.md) · [Оглавление раздела](README.md) · [GraphQL в .NET: HotChocolate, DataLoader, пагинация](05-graphql-hotchocolate.md) →

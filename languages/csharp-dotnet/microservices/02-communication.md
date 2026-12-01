[Главная](../../../README.md) → [C#/.NET](../README.md) → [Микросервисы](README.md) → Коммуникация между сервисами: практика C#/.NET

# Коммуникация между сервисами: практика C#/.NET

> Передавай отмену через HTTP и RPC, а для сообщений делай транзакционную границу обработчика явной.

[Общая теория](../../../architecture/microservices/02-communication.md).

## Содержание

- [HTTP/REST](#httprest)
- [gRPC](#grpc)
- [Message Broker](#message-broker)
- [См. также](#см-также)

## HTTP/REST

Контекст: ASP.NET Core 8, `HttpClient` из .NET 8. Для минимальных маршрутов достаточно Web SDK. Два фрагмента ниже относятся к разным сторонам вызова; бизнес-хранилище и DI здесь опущены.

```csharp
app.MapGet("/api/v1/orders/{id:guid}", async (
    Guid id, IOrderQueries queries, CancellationToken ct) =>
{
    var order = await queries.FindAsync(id, ct);
    return order is null ? Results.NotFound() : Results.Ok(order);
});
```

Префикс v1 — выбор этого контракта, не автоматическое версионирование. Сервис должен реально поддерживать опубликованную схему. Клиент отменяет ожидание и освобождает response:

```csharp
using var deadline = CancellationTokenSource.CreateLinkedTokenSource(ct);
deadline.CancelAfter(TimeSpan.FromSeconds(1));
using var response = await http.GetAsync(
    $"/api/v1/orders/{id}", deadline.Token);
response.EnsureSuccessStatusCode();
var order = await response.Content.ReadFromJsonAsync<OrderSummary>(
    cancellationToken: deadline.Token);
```

`http` — настроенный через DI клиент с BaseAddress, `OrderSummary` — DTO согласованной схемы. Отмена этого GET не доказывает ничего о результате ранее отправленной команды создания. Повтор POST допустим только при выбранной серверной защите от повторного эффекта.

## gRPC

Контекст: ASP.NET Core gRPC 8; сервер использует `Grpc.AspNetCore`, клиент — `Grpc.Net.Client`, генерация — `Grpc.Tools` и `Google.Protobuf`. Patch-версии пакетов этим фрагментом не зафиксированы: это схема интеграции, не воспроизводимый package manifest. Типы генерируются из [общего proto-контракта](../../../architecture/microservices/02-communication.md#grpc); для примера в .proto задаётся `option csharp_namespace = "OrderContracts";`.

```csharp
builder.Services.AddGrpc();
// After builder.Build():
app.MapGrpcService<OrderGrpcService>();
```

```csharp
public sealed class OrderGrpcService(IOrderQueries queries)
    : OrderContracts.Orders.OrdersBase
{
    public override async Task<OrderContracts.OrderReply> GetOrder(
        OrderContracts.GetOrderRequest request,
        Grpc.Core.ServerCallContext context)
    {
        var order = await queries.FindAsync(
            Guid.Parse(request.OrderId), context.CancellationToken);
        if (order is null)
            throw new Grpc.Core.RpcException(
                new Grpc.Core.Status(Grpc.Core.StatusCode.NotFound, "Order not found"));
        return new OrderContracts.OrderReply
        {
            OrderId = order.Id.ToString(),
            AmountMinor = order.AmountMinor,
            Currency = order.Currency
        };
    }
}
```

В этом фрагменте предполагается валидный Guid; реальный обработчик отдельно возвращает InvalidArgument для некорректного идентификатора. На стороне клиента `GetOrderAsync` получает `deadline: DateTime.UtcNow.AddSeconds(1)` и `cancellationToken: ct`. Deadline не превращает удалённое изменение в локальную транзакцию. Streaming требует отдельных контрактов и управления чтением/отменой; пример показывает только unary RPC.

## Message Broker

Универсального метода Publish для Kafka и RabbitMQ нет. Не маскируем неизвестную настройку брокера абстракцией с обещанием гарантированной доставки. Общая граница приложения может выглядеть так:

```csharp
public sealed record OrderPlaced(Guid MessageId, Guid OrderId);
public interface IOrderPlacedHandler
{
    Task HandleAsync(OrderPlaced message, CancellationToken ct);
}
```

Адаптер транспорта десериализует сообщение, вызывает handler и подтверждает его только после успешной фиксации локальной работы. При исключении он применяет настроенную политику повторов/разбора. Конкретные ack/nack, гарантии порядка и durable-настройки должны проверяться по документации выбранного транспорта.

[Рабочая граница Inbox/Outbox с EF Core](05-saga-outbox.md) раскрывает, что именно handler обязан фиксировать. Этот интерфейс сам по себе не обеспечивает ни дедупликацию, ни доставку.

## См. также

- [Polly](04-reliability-polly.md) — бюджет и повторы HTTP GET.
- [Observability](07-observability.md) — перенос контекста и диагностика.

---

← [Архитектурные парадигмы и миграция: практика C#/.NET](01-architecture-paradigms.md) · [Оглавление раздела](README.md) · [Паттерны данных: практика C#/.NET](03-data-patterns.md) →

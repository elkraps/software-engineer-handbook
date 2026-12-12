[Главная](../../../README.md) → [C# и .NET](../README.md) → [Сети в C#/.NET](README.md) → DNS, pooling, таймауты и отмена в .NET

# DNS, pooling, таймауты и отмена в .NET

> DNS, connect timeout, общий deadline и отмена чтения тела ограничивают разные участки HTTP-запроса.

## Содержание

- [Бюджеты времени](#бюджеты-времени)
- [Пример кооперативной отмены](#пример-кооперативной-отмены)
- [Повтор и диагностика](#повтор-и-диагностика)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Бюджеты времени

.NET 8/C# 12. `HttpClient.Timeout` относится к операции клиента; при `ResponseHeadersRead` успешный SendAsync заканчивается на headers. Для чтения body передают подходящий token отдельно. `ConnectTimeout` не заменяет бюджет всей цепочки, включая ожидание пула и обработку.

PooledConnectionLifetime помогает ограничить возраст переиспользуемых соединений; нельзя ожидать DNS lookup на каждый вызов. Смена IP не уничтожает уже открытые TCP-соединения. Источники: [HttpClient guidelines](https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient-guidelines), [HttpClient API](https://learn.microsoft.com/en-us/dotnet/api/system.net.http.httpclient?view=net-8.0).

## Пример кооперативной отмены

Самостоятельная консольная программа без сети. Локальный handler представляет незавершённый transport; тест не зависит от случайной задержки внешнего сервера.

```csharp
using System.Net;

using var caller = new CancellationTokenSource();
using var budget = CancellationTokenSource.CreateLinkedTokenSource(caller.Token);
budget.CancelAfter(TimeSpan.FromSeconds(5));
using var client = new HttpClient(new WaitingHandler())
{
    Timeout = Timeout.InfiniteTimeSpan
};
using var request = new HttpRequestMessage(HttpMethod.Get, "https://example.test/");
Task<HttpResponseMessage> pending = client.SendAsync(request,
    HttpCompletionOption.ResponseHeadersRead, budget.Token);
caller.Cancel();
try
{
    using var response = await pending;
}
catch (OperationCanceledException) when (budget.IsCancellationRequested)
{
    Console.WriteLine("Cancelled by caller or budget.");
}

public sealed class WaitingHandler : HttpMessageHandler
{
    protected override async Task<HttpResponseMessage> SendAsync(
        HttpRequestMessage request, CancellationToken cancellationToken)
    {
        await Task.Delay(Timeout.Infinite, cancellationToken);
        return new HttpResponseMessage(HttpStatusCode.OK);
    }
}
```

Вывод: `Cancelled by caller or budget.`. Чтобы различить причину, сначала проверяют caller token, затем deadline policy. Одно исключение OperationCanceledException само по себе не доказывает конкретный сетевой этап.

## Повтор и диагностика

После отмены удалённый сервер мог уже применить изменение. Для POST нужен контракт idempotency, а не автоматический retry любого timeout. Общий deadline должен включать повторы и backoff.

На практике сопоставляют DNS/connect/TLS-этапы и queue time с логами upstream. Пример выше проверяет распространение отмены, но не доказывает работу реального resolver, TLS и connection pool.

## Подводные камни

- Ловить любой OperationCanceledException и выдавать «сервер недоступен».
- Создавать новый полный budget для каждой попытки.
- Отменять ожидание и считать удалённую транзакцию отменённой.

## См. также

- [Сетевая диагностика](../../../backend/networking/09-diagnostics.md).
- [Отмена async-операций](../async-await/08-cancellation.md).

---

← [HttpClient и SocketsHttpHandler](01-httpclient.md) · [Оглавление раздела](README.md) · [WebSocket и SignalR в ASP.NET Core](03-websockets-signalr.md) →

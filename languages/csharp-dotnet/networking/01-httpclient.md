[Главная](../../../README.md) → [C# и .NET](../README.md) → [Сети в C#/.NET](README.md) → HttpClient и SocketsHttpHandler

# HttpClient и SocketsHttpHandler

> HttpClient переиспользует transport через handler; жизненный цикл handler важнее самого числа объектов HttpClient.

## Содержание

- [Рамка и конфигурация](#рамка-и-конфигурация)
- [Самостоятельная программа](#самостоятельная-программа)
- [Конкуренция и настройки](#конкуренция-и-настройки)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Рамка и конфигурация

.NET 8/C# 12. Пример — консольный клиент для собственного HTTPS-стенда. Переменная `DEMO_URL` обязательна; в ней нет credentials. Тайминги ниже — учебные значения, а не рекомендация для всех upstream.

Долгоживущий handler управляет пулом; `PooledConnectionLifetime` ограничивает reuse соединений и помогает обновлять адрес при DNS-изменениях. Это не активный таймер обновления DNS и не deadline запроса. Альтернатива — HttpClientFactory с управлением handlers. Основание: [Microsoft HttpClient guidelines](https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient-guidelines).

## Самостоятельная программа

```csharp
using System.Net;

string url = Environment.GetEnvironmentVariable("DEMO_URL")
    ?? throw new InvalidOperationException("DEMO_URL is required.");
using var handler = new SocketsHttpHandler
{
    PooledConnectionLifetime = TimeSpan.FromMinutes(2),
    PooledConnectionIdleTimeout = TimeSpan.FromMinutes(1),
    ConnectTimeout = TimeSpan.FromSeconds(3),
    MaxConnectionsPerServer = 8,
    AutomaticDecompression = DecompressionMethods.GZip
};
using var client = new HttpClient(handler)
{
    Timeout = Timeout.InfiniteTimeSpan
};
using var budget = new CancellationTokenSource(TimeSpan.FromSeconds(10));
using var request = new HttpRequestMessage(HttpMethod.Get, url);
using var response = await client.SendAsync(request,
    HttpCompletionOption.ResponseHeadersRead, budget.Token);
response.EnsureSuccessStatusCode();
await using var body = await response.Content.ReadAsStreamAsync(budget.Token);
long received = 0;
byte[] buffer = new byte[4096];
while (true)
{
    int read = await body.ReadAsync(buffer, budget.Token);
    if (read == 0)
        break;
    received += read;
    if (received > 1024 * 1024)
        throw new InvalidDataException("Response body limit exceeded.");
}
Console.WriteLine($"Received {received} bytes.");
```

Токен передаётся и в отправку, и в чтение тела; response и stream освобождаются. Лимит защищает пример от неограниченного ответа, включая распакованные данные. Программа выполняет один запрос ради демонстрации; в сервисе client/handler переиспользуются между запросами.

## Конкуренция и настройки

При совместном использовании не меняют DefaultRequestHeaders для каждого пользователя; нужные headers задают на отдельном HttpRequestMessage. Для разных политик credentials, proxy или cookies оценивают разделение handlers, чтобы не смешивать контексты.

`MaxConnectionsPerServer` не является универсальным лимитом числа выполняющихся HTTP/2 streams. При необходимости общий concurrency limit вводится на уровне приложения.

## Подводные камни

- Создавать новый handler на каждый запрос сервиса.
- Оставить бесконечный Timeout без token budget.
- Считать ResponseHeadersRead завершённым чтением тела.

## См. также

- [Pooling](../../../backend/networking/07-connections.md).
- [Таймауты и отмена](02-timeouts.md).

---

[Оглавление раздела](README.md) · [DNS, pooling, таймауты и отмена в .NET](02-timeouts.md) →

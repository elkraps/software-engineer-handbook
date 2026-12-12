[Главная](../../../README.md) → [C# и .NET](../README.md) → [Сети в C#/.NET](README.md) → WebSocket и SignalR в ASP.NET Core

# WebSocket и SignalR в ASP.NET Core

> Raw WebSocket требует собственного протокола, а SignalR добавляет модель hubs и клиентов поверх поддерживаемых транспортов.

## Содержание

- [Границы примера](#границы-примера)
- [Самостоятельный сервер](#самостоятельный-сервер)
- [Что добавляет SignalR](#что-добавляет-signalr)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Границы примера

ASP.NET Core 8/C# 12, web-проект `Microsoft.NET.Sdk.Web`, без внешних пакетов. Программа привязана к loopback HTTP для локального исследования. Она не содержит входа пользователя и не предназначена для публикации в интернет. Для внешнего сервиса добавляют HTTPS, аутентификацию, авторизацию сообщений и доверенные origins.

Raw `/ws` собирает fragments в сообщение с лимитом 64 KiB и возвращает echo. У соединения учебный lifetime 1 минута, чтобы медленный или бездействующий клиент не удерживал пример бесконечно. Это не production idle policy.

## Самостоятельный сервер

```csharp
using System.Net.WebSockets;
using Microsoft.AspNetCore.SignalR;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSignalR(options => options.MaximumReceiveMessageSize = 16 * 1024);
var app = builder.Build();
var socketOptions = new WebSocketOptions { KeepAliveInterval = TimeSpan.FromSeconds(20) };
socketOptions.AllowedOrigins.Add("http://127.0.0.1:5088");
app.UseWebSockets(socketOptions);
app.Map("/ws", async context =>
{
    if (!context.WebSockets.IsWebSocketRequest)
    {
        context.Response.StatusCode = 400;
        return;
    }
    using var socket = await context.WebSockets.AcceptWebSocketAsync();
    using var lifetime = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
    lifetime.CancelAfter(TimeSpan.FromMinutes(1));
    byte[] buffer = new byte[1024];
    using var message = new MemoryStream();
    try
    {
        while (socket.State == WebSocketState.Open)
        {
            var result = await socket.ReceiveAsync(new ArraySegment<byte>(buffer), lifetime.Token);
            if (result.MessageType == WebSocketMessageType.Close)
            {
                await socket.CloseOutputAsync(WebSocketCloseStatus.NormalClosure,
                    "Closed.", lifetime.Token);
                break;
            }
            if (message.Length + result.Count > 64 * 1024)
            {
                await socket.CloseOutputAsync(WebSocketCloseStatus.MessageTooBig,
                    "Message too large.", lifetime.Token);
                break;
            }
            await message.WriteAsync(buffer.AsMemory(0, result.Count), lifetime.Token);
            if (result.EndOfMessage)
            {
                await socket.SendAsync(new ArraySegment<byte>(message.ToArray()),
                    result.MessageType, endOfMessage: true, lifetime.Token);
                message.SetLength(0);
            }
        }
    }
    catch (OperationCanceledException) when (lifetime.IsCancellationRequested)
    {
        socket.Abort();
        app.Logger.LogDebug("WebSocket lifetime ended.");
    }
    catch (WebSocketException error)
    {
        socket.Abort();
        app.Logger.LogWarning("WebSocket transport ended: {Code}", error.WebSocketErrorCode);
    }
});
app.MapHub<EchoHub>("/hub");
app.Run("http://127.0.0.1:5088");

public sealed class EchoHub : Hub
{
    public string Echo(string message)
    {
        if (message is null || message.Length > 4096)
            throw new HubException("Message too large.");
        return message;
    }
}
```

Raw endpoint сохраняет request pipeline до окончания обработки socket. Receive и Send сериализованы; production-параллелизм требует отдельного единственного send loop и ограниченной исходящей очереди. Основание: [ASP.NET Core WebSockets](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/websockets?view=aspnetcore-8.0).

## Что добавляет SignalR

Hub предоставляет вызовы методов и протокол клиентов; поддерживаются несколько transport-вариантов, но их доступность и выбор зависят от клиента и сервера. Это не прямая совместимость с произвольным WebSocket echo-клиентом. [SignalR introduction](https://learn.microsoft.com/en-us/aspnet/core/signalr/introduction?view=aspnetcore-8.0).

Для нескольких экземпляров оценивают affinity и backplane либо managed service. Существующее соединение остаётся связано с экземпляром; reconnect не заменяет восстановление пропущенных бизнес-событий. [SignalR scaling](https://learn.microsoft.com/en-us/aspnet/core/signalr/scale?view=aspnetcore-8.0).

## Подводные камни

- Считать AllowedOrigins аутентификацией: клиент без Origin остаётся отдельным случаем.
- Хранить пользовательское состояние в короткоживущем экземпляре Hub.
- Считать SignalR группой доступа без проверки членства и права подписки.

## См. также

- [WebSocket, SSE и polling](../../../backend/networking/06-websockets.md).
- [Memory и буферы](../buffers/02-memory.md).

---

← [DNS, pooling, таймауты и отмена в .NET](02-timeouts.md) · [Оглавление раздела](README.md)

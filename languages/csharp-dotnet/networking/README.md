[Главная](../../../README.md) → [C# и .NET](../README.md) → Сети в C#/.NET

# Сети в C#/.NET

HttpClient, временные бюджеты и локальная лаборатория WebSocket/SignalR.

## Порядок чтения

1. [HttpClient и SocketsHttpHandler](01-httpclient.md).
2. [DNS, pooling, таймауты и отмена в .NET](02-timeouts.md).
3. [WebSocket и SignalR в ASP.NET Core](03-websockets-signalr.md).

## Версии и источники

Рамка: .NET/ASP.NET Core 8, C# 12. Каждый C#-блок — отдельная программа с implicit usings и nullable; WebSocket/SignalR использует Microsoft.NET.Sdk.Web. Для клиентских примеров используется Microsoft.NET.Sdk и OutputType Exe. Документация Microsoft может перенаправлять старые view на общие страницы новых версий: API дополнительно проверяется компиляцией под net8.0. Локальный echo-сервер не содержит пользовательской аутентификации.

Первичные источники указаны рядом с соответствующими механизмами. Материалы сверены 12 декабря 2026 года.

## Связанные материалы

- [Общая теория](../../../backend/networking/README.md).
- [Kestrel](../aspnet-core/01-kestrel.md).

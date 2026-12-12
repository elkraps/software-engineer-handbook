[Главная](../../README.md) → [Backend](../README.md) → Сети для backend-разработчика

# Сети для backend-разработчика

Путь backend-запроса от разрешения имени до прикладного результата. Общая теория отделена от реализации HttpClient, Kestrel и SignalR.

## Порядок чтения

1. [Путь запроса и сетевые уровни](01-request-path.md).
2. [DNS и кеширование адресов](02-dns.md): делегация, resolver, TTL, отрицательный кеш и диагностика.
3. [TCP, UDP и QUIC](03-transports.md): контракты сокетов, ACK и потери, окна, закрытие и практический эксперимент.
4. [TLS и проверка сертификатов](04-tls.md).
5. [HTTP/1.1, HTTP/2 и HTTP/3](05-http.md): framing, streams, flow control, HPACK/QPACK и неполное тело ответа.
6. [WebSocket, SSE и polling](06-websockets.md).
7. [Соединения, keep-alive и pooling](07-connections.md).
8. [Proxy, балансировка и forwarded headers](08-proxies.md).
9. [Таймауты, обрывы и диагностика](09-diagnostics.md).

## Версии и источники

Основные источники — RFC DNS, TCP, UDP, QUIC, TLS, HTTP и WebSocket; ссылки даны в главах. Версии протоколов и конкретные возможности библиотек не смешиваются.

Первичные источники указаны рядом с соответствующими механизмами. Материалы сверены 12 декабря 2026 года.

## Связанные материалы

- [Практика C#/.NET](../../languages/csharp-dotnet/networking/README.md).
- [API и протоколы](../api-design/README.md).

[Главная](../../README.md) → [Backend](../README.md) → [Сети для backend-разработчика](README.md) → Proxy, балансировка и forwarded headers

# Proxy, балансировка и forwarded headers

> Proxy создаёт дополнительный сетевой участок и границу доверия: наблюдаемый клиент приложения может быть промежуточным узлом.

## Содержание

- [Forward и reverse proxy](#forward-и-reverse-proxy)
- [Forwarded headers](#forwarded-headers)
- [Балансировка и долгие соединения](#балансировка-и-долгие-соединения)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Forward и reverse proxy

Forward proxy обслуживает исходящие запросы клиента, reverse proxy принимает трафик для набора серверов. L4-балансировка работает с транспортными соединениями, L7 может учитывать HTTP authority, path и headers.

TLS termination на балансировщике отделяет внешнее TLS-соединение от внутреннего. Приложение может видеть HTTP и адрес proxy, хотя пользователь пришёл по HTTPS. Важны сохранение схемы, имени хоста и достоверного адреса клиента.

## Forwarded headers

`Forwarded` стандартизует передачу отдельных сведений о промежуточных узлах; `X-Forwarded-*` также широко используются. Это данные, требующие доверенной интерпретации. Источник: [RFC 7239](https://www.rfc-editor.org/rfc/rfc7239.html).

```text
Internet client -> trusted proxy -> application
Untrusted X-Forwarded-For -> discard/rewrite at boundary
Application -> accept only configured trusted proxy chain
```

Приложение задаёт известные proxies/networks и допустимую длину цепочки. Нельзя доверять любому присланному клиентом адресу для rate limit или аудита. В ASP.NET Core обработка forwarded headers должна происходить достаточно рано, до решений, зависящих от scheme и client IP. Источник: [Microsoft proxy configuration](https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/proxy-load-balancer?view=aspnetcore-8.0).

## Балансировка и долгие соединения

Проверка здоровья влияет на новые подключения, но не гарантирует миграцию уже открытого WebSocket. Drain прекращает принятие новой работы и даёт существующей завершиться в пределах бюджета. Sticky sessions помогают определённым сценариям, но не заменяют восстановление после потери экземпляра.

Для SignalR требуется оценить negotiation, транспорт и выбранный backplane или managed service. Общая шина уведомлений не переносит TCP-соединение между процессами.

## Подводные камни

- Доверять forwarded headers от всего интернета.
- Исправлять HTTPS redirect loop отключением проверки вместо настройки scheme.
- Считать 502 доказательством отсутствия бизнес-эффекта upstream.

## См. также

- [Kestrel и reverse proxy](../../languages/csharp-dotnet/aspnet-core/01-kestrel.md).
- [WebSocket](06-websockets.md).

---

← [Соединения, keep-alive и pooling](07-connections.md) · [Оглавление раздела](README.md) · [Таймауты, обрывы и диагностика](09-diagnostics.md) →

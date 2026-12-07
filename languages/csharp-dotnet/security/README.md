[Главная](../../../README.md) → [C# и .NET](../README.md) → Безопасность в ASP.NET Core

# Безопасность в ASP.NET Core

Практика проверки личности и доступа. Примеры рассчитаны на ASP.NET Core 10; общая теория находится в [Backend](../../../backend/security/README.md).

## Порядок чтения

1. [Аутентификация, политики и доступ к ресурсам](01-authentication-authorization.md) — JWT bearer, claims, requirements, handler и сценарии проверки.

## Границы раздела

Пример проверяет JWT внешнего issuer. Полноценное приложение с cookie-login, OIDC callback, управлением пользователями и refresh-сессиями сюда пока не входит.

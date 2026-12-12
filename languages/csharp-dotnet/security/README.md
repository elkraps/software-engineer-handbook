[Главная](../../../README.md) → [C# и .NET](../README.md) → Безопасность в ASP.NET Core

# Безопасность в ASP.NET Core

Практика проверки личности и доступа. Примеры рассчитаны на ASP.NET Core 10; общая теория находится в [Backend](../../../backend/security/README.md).

## Порядок чтения

1. [Аутентификация, политики и доступ к ресурсам](01-authentication-authorization.md) — JWT bearer, claims, requirements, handler и сценарии проверки.
2. [ASP.NET Core Identity: пользователи и вход](02-identity.md) — stores, SignInManager, MFA-переходы и security stamp.
3. [OIDC-вход с cookies, PKCE и logout](03-oidc.md) — отдельный web-пример внешнего входа и защищённого выхода.

## Границы раздела

Первый пример проверяет JWT внешнего issuer. Identity разбирается на базе штатного шаблона и вспомогательного класса; OIDC — отдельное web-приложение для зарегистрированного провайдера. Production-store, доставка email, client credentials и сквозные проверки с реальным identity provider требуют настройки окружения. OIDC-пример использует Microsoft.AspNetCore.Authentication.OpenIdConnect 10.0.3; источники продолжения проверены 12 декабря 2026 года.

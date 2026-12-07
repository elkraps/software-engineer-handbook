[Главная](../../README.md) → [Backend](../README.md) → Безопасность backend

# Безопасность backend

От модели доверия до жизненного цикла сессии и токенов. Общие механизмы не привязаны к языку; [пример ASP.NET Core](../../languages/csharp-dotnet/security/README.md) вынесен в языковой раздел.

## Порядок чтения

1. [Аутентификация, авторизация и модель доверия](01-authentication-authorization.md) — границы доверия, модели доступа и проверка конкретного объекта.
2. [Cookies и серверные сессии](02-cookies-sessions.md) — хранение состояния, сроки жизни, CSRF и несколько экземпляров приложения.
3. [OAuth 2.0 и OpenID Connect](03-oauth-oidc.md) — участники, назначение токенов, Authorization Code и PKCE.
4. [JWT, refresh tokens и logout](04-jwt-refresh-logout.md) — валидация, ротация, повторное использование и отзыв.

После теории: [безопасность в ASP.NET Core](../../languages/csharp-dotnet/security/01-authentication-authorization.md).

## Границы серии

Это серия об идентичности и доступе, а не полный курс application security. Хеширование паролей, MFA, восстановление аккаунта, подробная защита от XSS, управление секретами и аудит требуют отдельных материалов. CORS и CSRF здесь рассматриваются в контексте сессий.

## Источники

Ссылки на OWASP, RFC и Microsoft Learn приведены рядом с соответствующими объяснениями. Проверены 7 декабря 2026 года. Для OAuth учтён Security BCP RFC 9700; примеры платформы привязаны к ASP.NET Core 10.

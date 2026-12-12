[Главная](../../../README.md) → [C# и .NET](../README.md) → [Безопасность](README.md) → Безопасность в ASP.NET Core: handlers, policies и ресурсы

# Безопасность в ASP.NET Core: handlers, policies и ресурсы

> Authentication handler строит проверенный principal, а authorization policy определяет доступ к endpoint и конкретному объекту.

Пример рассчитан на ASP.NET Core 10 и JWT access tokens внешнего доверенного issuer. Это API, а не сервер выдачи токенов. Общая теория: [модель доверия](../../../backend/security/01-authentication-authorization.md).

## Содержание

- [Схема и middleware](#схема-и-middleware)
- [Полный пример API](#полный-пример-api)
- [Claims и доступ к объекту](#claims-и-доступ-к-объекту)
- [Cookies и OIDC](#cookies-и-oidc)
- [Проверка поведения](#проверка-поведения)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Схема и middleware

Схема — имя, handler и настройки. `Authenticate` проверяет credentials и создаёт `ClaimsPrincipal`; `Challenge` запрашивает аутентификацию, `Forbid` сообщает об отказе уже аутентифицированному субъекту. JWT bearer handler отвечает статусами, а cookie handler может перенаправлять браузер. Источник: [Microsoft: authentication](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/?view=aspnetcore-10.0).

Порядок для примера: routing → authentication → authorization → endpoint. Если используется CORS middleware, его размещают после routing и до authorization. Настройка authentication сама по себе не закрывает endpoints.

## Полный пример API

В web-проекте `net10.0` нужна зависимость `Microsoft.AspNetCore.Authentication.JwtBearer` версии `10.0.x`, согласованной с обслуживаемой версией платформы. Конкретный patch фиксируют в проекте. Настройки `Authentication:Authority` и `Authentication:Audience` задают доверенный HTTPS issuer и идентификатор API. Здесь предполагается issuer с OIDC discovery и подписанными access tokens `RS256`.

Код целиком помещается в `Program.cs`. Хранилище документов демонстрационное и неизменяемое; выдачи токенов и endpoint входа здесь нет.

```csharp
using System.Security.Claims;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Authorization;
using Microsoft.IdentityModel.Tokens;

var builder = WebApplication.CreateBuilder(args);
var authority = builder.Configuration["Authentication:Authority"]
    ?? throw new InvalidOperationException("Authentication authority is required.");
var audience = builder.Configuration["Authentication:Audience"]
    ?? throw new InvalidOperationException("Authentication audience is required.");

builder.Services
    .AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(options =>
    {
        options.Authority = authority;
        options.Audience = audience;
        options.RequireHttpsMetadata = true;
        options.MapInboundClaims = false;
        options.TokenValidationParameters = new TokenValidationParameters
        {
            ValidateIssuer = true,
            ValidateAudience = true,
            ValidateLifetime = true,
            RequireExpirationTime = true,
            RequireSignedTokens = true,
            ValidateIssuerSigningKey = true,
            ValidAlgorithms = new[] { SecurityAlgorithms.RsaSha256 },
            ClockSkew = TimeSpan.FromSeconds(30)
        };
    });

builder.Services.AddAuthorization(options =>
{
    options.FallbackPolicy = new AuthorizationPolicyBuilder()
        .RequireAuthenticatedUser()
        .Build();

    options.AddPolicy("ReadDocument", policy =>
    {
        policy.RequireAuthenticatedUser();
        policy.RequireClaim("permission", "documents.read");
        policy.AddRequirements(new DocumentOwnerRequirement());
    });
});
builder.Services.AddSingleton<IAuthorizationHandler, DocumentOwnerHandler>();

var documents = new Dictionary<int, Document>
{
    [42] = new(42, "user-123", "tenant-a", "Example document")
};

var app = builder.Build();
app.UseHttpsRedirection();
app.UseRouting();
app.UseAuthentication();
app.UseAuthorization();

app.MapGet("/health", () => Results.Ok(new { status = "ok" }))
    .AllowAnonymous();

app.MapGet("/documents/{id:int}", async (
    int id, ClaimsPrincipal user, IAuthorizationService authorization) =>
{
    if (!documents.TryGetValue(id, out var document))
        return Results.NotFound();

    var result = await authorization.AuthorizeAsync(
        user, document, "ReadDocument");

    if (!result.Succeeded)
        return Results.Forbid();

    return Results.Ok(new { document.Id, document.Title });
}).RequireAuthorization();

app.Run();

public sealed record Document(
    int Id, string OwnerSubject, string TenantId, string Title);

public sealed class DocumentOwnerRequirement : IAuthorizationRequirement { }

public sealed class DocumentOwnerHandler
    : AuthorizationHandler<DocumentOwnerRequirement, Document>
{
    protected override Task HandleRequirementAsync(
        AuthorizationHandlerContext context,
        DocumentOwnerRequirement requirement,
        Document resource)
    {
        var subject = context.User.FindFirstValue("sub");
        var tenant = context.User.FindFirstValue("tenant_id");

        if (subject is not null && tenant is not null &&
            subject == resource.OwnerSubject && tenant == resource.TenantId)
        {
            context.Succeed(requirement);
        }

        return Task.CompletedTask;
    }
}
```

`Authority` задаёт доверенный источник metadata и ключей; `Audience` ограничивает получателя. Алгоритм в примере выбран по контракту issuer и должен соответствовать его реальной конфигурации. Произвольные issuer из запроса не допускаются. Основание: [Microsoft: JWT bearer authentication](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/configure-jwt-bearer-authentication?view=aspnetcore-10.0).

Fallback policy закрывает endpoints без authorization metadata, но не добавляется к каждой именованной политике. Поэтому `ReadDocument` явно требует аутентификацию. Несколько requirements в политике должны пройти все; `AllowAnonymous` отключает принудительную авторизацию endpoint. Источник: [Microsoft: policies](https://learn.microsoft.com/en-us/aspnet/core/security/authorization/policies?view=aspnetcore-10.0).

## Claims и доступ к объекту

`permission` и `tenant_id` — договорённость этого примера с issuer, не универсальные claims. При `MapInboundClaims = false` имя `sub` сохраняется. Если провайдер использует `scope` со значением `documents.read documents.write`, нельзя проверять его через `RequireClaim("scope", "documents.read")`: нужен разбор отдельных scopes согласно контракту провайдера.

Endpoint требует входа до загрузки документа; после загрузки `AuthorizeAsync` передаёт сам объект в handler. Обычный атрибут или endpoint policy до выполнения обработчика ещё не располагает этим доменным объектом. Источник: [Microsoft: resource-based authorization](https://learn.microsoft.com/en-us/aspnet/core/security/authorization/resource-based?view=aspnetcore-10.0).

В примере чужой существующий документ даёт 403. Если контракт требует скрывать существование, возвращают согласованный 404 и ограничивают область поиска. Для БД tenant-фильтрация должна применяться к запросу; изменение объекта требует повторной проверки инвариантов при записи. Singleton handler допустим здесь, поскольку не хранит состояние и не использует scoped-зависимости.

## Cookies и OIDC

Для серверного веб-приложения обычная комбинация — cookie как локальная схема и OIDC как схема challenge. OIDC middleware завершает внешний вход, после чего cookie handler поддерживает локальную аутентификацию. Это другой сценарий, чем проверка access token в API.

В ASP.NET Core 10 известные фреймворку API endpoints при cookie authentication возвращают 401/403 вместо перенаправления на вход; для страниц поведение может отличаться. При нескольких схемах нужно явно задать defaults или привязку к policy. Источник: [Microsoft: cookie authentication](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/cookie?view=aspnetcore-10.0).

Для cookie-запросов, изменяющих состояние, нужна antiforgery-защита. Пример выше обслуживает чтение через bearer и не демонстрирует ни cookie-login, ни безопасный обработчик HTML-формы. [Теория cookies и CSRF](../../../backend/security/02-cookies-sessions.md).

## Проверка поведения

Для интеграционных тестов проверяются HTTP-результаты с контролируемым issuer и тестовыми ключами. Подмена authentication handler проверяет политики, но не доказывает корректность JWT validation.

| Сценарий | Ожидаемый результат примера |
|---|---|
| `/health` без токена | 200 |
| Документ без токена | 401 с bearer challenge |
| Неверная подпись, issuer, audience или истёкший за допустимый skew токен | 401 |
| Действительный токен без `documents.read` | 403 |
| Верное permission, чужой `sub` или tenant | 403 |
| Верные permission, `sub` и tenant | 200 |
| Несуществующий документ при действительном токене | 404 |

Полезен отдельный тест handler на отсутствующие claims: два отсутствующих значения не должны ошибочно давать доступ. Для write-операций добавляют проверку конкурентного изменения владельца.

## Подводные камни

- Отключать валидацию issuer или audience ради устранения 401.
- Прикреплять ресурсную policy к endpoint и ожидать, что framework сам загрузит документ.
- Добавлять singleton handler со scoped `DbContext`.
- Считать подтверждённый tenant claim достаточным после отзыва членства без политики актуальности.

## См. также

- [JWT и отзыв](../../../backend/security/04-jwt-refresh-logout.md).
- [Middleware](../aspnet-core/03-middleware.md).
- [Интеграционные тесты](../testing/06-integration-tests.md).

---

[Оглавление раздела](README.md) · [Identity](02-identity.md) →

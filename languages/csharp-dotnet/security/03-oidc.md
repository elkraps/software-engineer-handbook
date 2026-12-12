[Главная](../../../README.md) → [C# и .NET](../README.md) → [Безопасность в ASP.NET Core](README.md) → OIDC-вход с cookies, PKCE и logout

# OIDC-вход с cookies, PKCE и logout

> OIDC handler завершает внешний вход, а cookie handler поддерживает локальную сессию; logout затрагивает их раздельно.

## Содержание

- [Конфигурация доверия](#конфигурация-доверия)
- [Самостоятельное web-приложение](#самостоятельное-web-приложение)
- [Что проверяет лаборатория](#что-проверяет-лаборатория)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Конфигурация доверия

ASP.NET Core 10, пакет `Microsoft.AspNetCore.Authentication.OpenIdConnect` **10.0.3**. Web-проект `net10.0`. Нужен зарегистрированный confidential client с Authorization Code и PKCE, HTTPS authority и разрешёнными redirect URI, включая `/signin-oidc` и `/signout-callback-oidc`.

Настройки `Oidc:Authority`, `Oidc:ClientId`, `Oidc:ClientSecret` получают из конфигурации; client secret хранится вне committed appsettings. Пример требует реального провайдера для входа. Он не является OAuth authorization server.

## Самостоятельное web-приложение

Handler обрабатывает protocol callbacks; вручную создавать для них endpoint не требуется. Logout — POST с проверкой antiforgery; после него открывается публичная страница без автоматического нового входа.

```csharp
using System.Net;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.Authentication.OpenIdConnect;

var builder = WebApplication.CreateBuilder(args);
string Required(string key) => builder.Configuration[key]
    ?? throw new InvalidOperationException($"Configuration {key} is required.");
builder.Services.AddAntiforgery();
builder.Services.AddAuthentication(options =>
{
    options.DefaultScheme = CookieAuthenticationDefaults.AuthenticationScheme;
    options.DefaultChallengeScheme = OpenIdConnectDefaults.AuthenticationScheme;
})
.AddCookie(options =>
{
    options.Cookie.HttpOnly = true;
    options.Cookie.SecurePolicy = CookieSecurePolicy.Always;
})
.AddOpenIdConnect(options =>
{
    options.Authority = Required("Oidc:Authority");
    options.ClientId = Required("Oidc:ClientId");
    options.ClientSecret = Required("Oidc:ClientSecret");
    options.ResponseType = "code";
    options.UsePkce = true;
    options.RequireHttpsMetadata = true;
    options.MapInboundClaims = false;
    options.SaveTokens = false;
});
builder.Services.AddAuthorization();
var app = builder.Build();
app.UseHttpsRedirection();
app.UseAuthentication();
app.UseAuthorization();
app.MapGet("/signed-out", () => Results.Text("Signed out."));
app.MapGet("/login", () => Results.Challenge(
    new AuthenticationProperties { RedirectUri = "/" },
    new[] { OpenIdConnectDefaults.AuthenticationScheme }));
app.MapGet("/", (HttpContext context, IAntiforgery antiforgery) =>
{
    var tokens = antiforgery.GetAndStoreTokens(context);
    string name = WebUtility.HtmlEncode(tokens.FormFieldName);
    string token = WebUtility.HtmlEncode(tokens.RequestToken
        ?? throw new InvalidOperationException("Antiforgery token was not generated."));
    string html = $"""<form method="post" action="/logout"><input type="hidden" name="{name}" value="{token}"><button>Sign out</button></form>""";
    return Results.Content(html, "text/html");
}).RequireAuthorization();
app.MapPost("/logout", async (HttpContext context, IAntiforgery antiforgery) =>
{
    try
    {
        await antiforgery.ValidateRequestAsync(context);
    }
    catch (AntiforgeryValidationException)
    {
        context.Response.StatusCode = StatusCodes.Status400BadRequest;
        return;
    }
    await context.SignOutAsync(CookieAuthenticationDefaults.AuthenticationScheme);
    await context.SignOutAsync(OpenIdConnectDefaults.AuthenticationScheme,
        new AuthenticationProperties { RedirectUri = "/signed-out" });
}).RequireAuthorization();
app.Run();
```

Источник конфигурации и handler flow: [Microsoft OIDC web authentication](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/configure-oidc-web-authentication?view=aspnetcore-10.0).

## Что проверяет лаборатория

С провайдером проверяют возврат из login, корреляцию callback, ошибочный state, неверный issuer, изменение ключей, POST logout без antiforgery token и повторный вход. Если провайдер не поддерживает ожидаемый end-session flow, семантику выхода настраивают по его контракту.

SaveTokens отключён, поскольку здесь нет downstream API. Если доступ к API появится, отдельно проектируют серверное хранение, обновление токенов и отзыв. Identity провайдера сопоставляют по issuer и subject; name/email — не универсальный ключ аккаунта.

## Подводные камни

- Отменять проверки state/nonce ради исправления callback.
- Подставлять произвольный returnUrl без проверки локальности.
- Обещать отзыв всех access tokens только после локального cookie logout.

## См. также

- [OAuth и OIDC](../../../backend/security/03-oauth-oidc.md).
- [Сессии](../../../backend/security/02-cookies-sessions.md).
- [Секреты](../../../backend/security/08-secrets.md).

---

← [ASP.NET Core Identity: пользователи и вход](02-identity.md) · [Оглавление раздела](README.md)

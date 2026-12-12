[Главная](../../../README.md) → [C# и .NET](../README.md) → [Безопасность в ASP.NET Core](README.md) → ASP.NET Core Identity: пользователи и вход

# ASP.NET Core Identity: пользователи и вход

> Identity управляет пользователями и локальным входом; его stores, cookies, token providers и UI образуют согласованную конфигурацию.

## Содержание

- [База приложения](#база-приложения)
- [Роли сервисов](#роли-сервисов)
- [Пример разбора результата входа](#пример-разбора-результата-входа)
- [Настройки и отзыв](#настройки-и-отзыв)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## База приложения

Рамка: ASP.NET Core 10. Для лаборатории можно создать Razor Pages приложение штатным шаблоном:

```bash
dotnet new webapp --auth Individual --framework net10.0 -o IdentityLab
```

Проверяют сгенерированный csproj и версии Identity/EF Core, настраивают устойчивый store и применяют миграции совместимой версией EF CLI. Шаблон является отправной точкой, а не готовой политикой регистрации, доставки email и восстановления. Нужны сохранение Data Protection keys, доверенный callback/host и configuration providers для секретов. Источник: [Microsoft Identity](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity?view=aspnetcore-10.0).

## Роли сервисов

| Сервис | Ответственность |
|---|---|
| UserManager | Пользователь, пароль, токены и изменения аккаунта |
| SignInManager | Вход, MFA-переходы и выпуск локальной сессии |
| IUserStore и дополнительные stores | Устойчивое хранение соответствующих возможностей |
| PasswordHasher | Формат и проверка password verifier |
| Token providers | Токены заданных назначений по правилам провайдера |

Нельзя заменить Identity одним вызовом AddAuthentication или использовать ISession как доказательство входа.

## Пример разбора результата входа

Полный вспомогательный класс для приложения с уже зарегистрированными Identity, stores и cookie schemes. Это не самостоятельный endpoint; вызывающий Razor Page обеспечивает antiforgery и внешний контракт ошибок. Код компилируется с FrameworkReference `Microsoft.AspNetCore.App` для `net10.0`.

```csharp
using Microsoft.AspNetCore.Identity;

public enum LoginOutcome
{
    SignedIn, RequiresMfa, LockedOut, NotAllowed, InvalidCredentials
}

public sealed class AccountLogin(SignInManager<IdentityUser> signIn)
{
    public async Task<LoginOutcome> LoginAsync(string userName, string password)
    {
        SignInResult result = await signIn.PasswordSignInAsync(
            userName, password, isPersistent: false, lockoutOnFailure: true);
        if (result.RequiresTwoFactor)
            return LoginOutcome.RequiresMfa;
        if (result.IsLockedOut)
            return LoginOutcome.LockedOut;
        if (result.IsNotAllowed)
            return LoginOutcome.NotAllowed;
        return result.Succeeded ? LoginOutcome.SignedIn : LoginOutcome.InvalidCredentials;
    }
}
```

Пароль не попадает в логи. Имена состояний нужны серверной логике и не означают, что публичный ответ должен раскрывать существование или блокировку аккаунта. RequiresMfa не является полноценным SignedIn: UI продолжает штатный двухфакторный flow.

## Настройки и отзыв

Явно проверяют требования подтверждения email, lockout и password policy. Lockout не заменяет общий rate limit, а MFA recovery требует отдельного процесса. При смене security stamp старые cookies обнаруживаются на следующей проверке, поэтому срок отзыва зависит от validation interval. Источник: [Identity configuration](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity-configuration?view=aspnetcore-10.0).

## Подводные камни

- Игнорировать RequiresTwoFactor и выпускать cookie самостоятельно.
- Подтверждать email на основании значения из клиентской формы.
- Считать cookie logout глобальным отзывом всех credentials.

## См. также

- [Хранение паролей](../../../backend/security/05-passwords.md).
- [MFA](../../../backend/security/06-mfa.md).
- [Восстановление](../../../backend/security/07-account-recovery.md).

---

← [Безопасность в ASP.NET Core: handlers, policies и ресурсы](01-authentication-authorization.md) · [Оглавление раздела](README.md) · [OIDC-вход с cookies, PKCE и logout](03-oidc.md) →

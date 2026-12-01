[Главная](../../../README.md) → [C#/.NET](../README.md) → [Микросервисы](README.md) → Архитектурные парадигмы и миграция: практика C#/.NET

# Архитектурные парадигмы и миграция: практика C#/.NET

> Изолируй контракт внешней системы в адаптере и проверяй преобразование отдельно от сетевого клиента.

[Общая теория](../../../architecture/microservices/01-architecture-paradigms.md).

## Содержание

- [Microservices](#microservices)
- [Anti-Corruption Layer (ACL)](#anti-corruption-layer-acl)

## Microservices

Контекст примеров: C# 12 / .NET 8. Используются стандартные типы платформы; библиотека DDD не требуется. Это отдельные учебные фрагменты, не проект сервисной платформы.

Внутри решения можно разделить `Orders.Domain`, `Orders.Application` и `Orders.Infrastructure`. Домен не ссылается на DTO CRM. Эти сборки остаются частями одного сервиса: отдельная сборка не равна отдельному развёртыванию. В модульном монолите похожая граница может существовать без сетевого вызова.

## Anti-Corruption Layer (ACL)

Клиент возвращает внешний DTO, адаптер проверяет известные значения и строит внутреннюю модель. Типы примера независимы от способа HTTP-аутентификации и сериализации.

```csharp
public sealed record CrmCustomer(string ClientCode, string Category);
public enum CustomerTier { Standard, Premium }
public sealed record Customer(string Id, CustomerTier Tier);

public interface ICrmClient
{
    Task<CrmCustomer> GetAsync(string id, CancellationToken ct);
}

public sealed class CrmAntiCorruptionLayer(ICrmClient client)
{
    public async Task<Customer> GetCustomerAsync(string id, CancellationToken ct)
    {
        var dto = await client.GetAsync(id, ct);
        if (string.IsNullOrWhiteSpace(dto.ClientCode))
            throw new InvalidOperationException("CRM customer ID is missing");

        var tier = dto.Category switch
        {
            "GOLD" => CustomerTier.Premium,
            "SILV" => CustomerTier.Standard,
            _ => throw new InvalidOperationException("Unsupported CRM category")
        };
        return new Customer(dto.ClientCode, tier);
    }
}
```

Ожидаемое поведение: GOLD становится Premium, SILV — Standard; неизвестная категория явно отклоняется. Здесь это выбранный контракт адаптера. Если продукт допускает неизвестный сегмент, введи отдельное значение и правило его использования вместо молчаливого понижения клиента.

Сетевая ошибка не превращается в «клиента нет»: она поднимается вызывающему коду. Производственный клиент отдельно настраивает timeout, аутентификацию и безопасное логирование. Переименование внешнего поля затрагивает DTO/адаптер; доменные правила продолжают работать с `Customer`.

---

[Оглавление раздела](README.md) · [Коммуникация между сервисами: практика C#/.NET](02-communication.md) →

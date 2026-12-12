[Главная](../../../README.md) → [C#/.NET](../README.md) → [Микросервисы](README.md) → GRASP в микросервисах и антипаттерны: практика C#/.NET

# GRASP в микросервисах и антипаттерны: практика C#/.NET

> Защити приложение от особенностей платёжного провайдера, сохранив важные бизнес-исходы.

[Общая теория](../../../architecture/microservices/09-antipatterns.md).

## Содержание

- [Protected Variations](#protected-variations)
- [Проверка адаптера](#проверка-адаптера)

## Protected Variations

Контекст: C# 12 / .NET 8, стандартные типы без сторонней библиотеки. Порт выражает не только успешный/неуспешный вызов, но и неопределённый результат:

```csharp
public enum PaymentStatus { Succeeded, Rejected, Unknown }
public sealed record PaymentRequest(
    Guid OperationId, long AmountMinor, string Currency);
public sealed record PaymentResult(PaymentStatus Status, string? ProviderReference);

public interface IPaymentGateway
{
    Task<PaymentResult> ChargeAsync(PaymentRequest request, CancellationToken ct);
    Task<PaymentResult> FindAsync(Guid operationId, CancellationToken ct);
}
```

Это контракт приложения, а не гарантия возможностей любого провайдера. Адаптер должен проверить, как провайдер поддерживает ключ операции, срок его хранения и поиск статуса. Если он не умеет найти платёж по ключу, одного интерфейса недостаточно: процесс восстановления нужно спроектировать иначе.

При потерянном ответе сохраняется Unknown и тот же OperationId. Процесс уточняет результат и не создаёт новый ключ для «повтора». Однозначный отказ Rejected должен опираться на документированное поведение провайдера. Отмена ожидания сама по себе таким отказом не является.

## Проверка адаптера

Проверь отображение суммы и валюты, повтор с прежним ключом, потерю ответа после списания, Unknown при невозможности установить статус и явный отказ. В тестах приложения можно подставить fake этого порта, но успешный fake не доказывает семантику реального API.

При смене провайдера OrderService сохраняет свои термины. Если новый провайдер иначе обрабатывает повтор или возврат, меняется и протокол восстановления; его нельзя скрыть только переименованием класса адаптера. [Локальные транзакции и внешний платёж](05-saga-outbox.md#saga--choreography).

---

← [Deployment: практика C#/.NET](08-deployment.md) · [Оглавление раздела](README.md) · [CQRS](10-cqrs.md) →

[Главная](../../../README.md) → [C#/.NET](../README.md) → [Микросервисы](README.md) → Observability: практика C#/.NET

# Observability: практика C#/.NET

> Добавляй диагностические события стандартными API и отделяй их создание от сбора и экспорта.

[Общая теория](../../../architecture/microservices/07-observability.md).

## Содержание

- [Distributed Tracing](#distributed-tracing)
- [Structured Logging](#structured-logging)
- [Metrics — RED и USE методы](#metrics--red-и-use-методы)
- [Health Checks](#health-checks)
- [См. также](#см-также)

## Distributed Tracing

Контекст: .NET 8, `System.Diagnostics.ActivitySource` из платформы. Ниже собственная instrumentation без зависимости доменного кода от OpenTelemetry. Экспортёр и ASP.NET/HttpClient instrumentation настраиваются в host отдельно; patch-версии сторонних пакетов здесь не предполагаются.

```csharp
private static readonly ActivitySource Source = new("Handbook.Orders");

public async Task ProcessAsync(CancellationToken ct)
{
    using var activity = Source.StartActivity("orders.process");
    activity?.SetTag("operation.kind", "checkout");
    try
    {
        await PersistAsync(ct);
    }
    catch (Exception)
    {
        activity?.SetStatus(ActivityStatusCode.Error);
        throw;
    }
}
```

`PersistAsync` — работа приложения, опущенная из фрагмента. Без слушателя StartActivity может вернуть null: instrumentation не должна менять бизнес-поведение. Для сбора нужно подписать provider на имя `Handbook.Orders` через его AddSource и настроить exporter. HTTP instrumentation и перенос контекста сообщений проверяются отдельно, сквозным вызовом нескольких компонентов.

Ожидаемая проверка: span сохранения виден в трассе запроса, исходящий HTTP связан с ней, consumer сообщения связан согласно настройкам транспорта. Отдельные несвязанные spans не доказывают корректную propagation.

## Structured Logging

Используем `ILogger`, доступный в ASP.NET Core; отдельный Serilog не обязателен:

```csharp
logger.LogInformation(
    "Order processing completed with {ItemCount} items", itemCount);
```

Шаблон сохраняет ItemCount отдельным полем при поддержке выбранного provider. Correlation/trace-поля и формат вывода настраиваются в host. Не интерполируй строку вместо template и не добавляй UserId, токены или тело заказа ради удобства поиска. Перед включением диагностических данных оцени их содержимое.

## Metrics — RED и USE методы

```csharp
private static readonly Meter Meter = new("Handbook.Orders");
private static readonly Counter<long> Completed = Meter.CreateCounter<long>(
    "orders.completed", unit: "{order}");
private static readonly Histogram<double> Duration = Meter.CreateHistogram<double>(
    "orders.processing.duration", unit: "s");

// After a confirmed result:
Completed.Add(1);
Duration.Record(elapsed.TotalSeconds);
```

Используется `System.Diagnostics.Metrics` из .NET 8. Это места измерения, не полный exporter. Host подписывается на Meter и выбирает сборщик. Для ошибок и незавершённых операций нужны свои наблюдения; счётчик успешных заказов их не показывает. OrderId не становится меткой временного ряда.

## Health Checks

Контекст: ASP.NET Core 8, встроенный health-check API. Для примера readiness дополнительно проверяет локальную БД через собственную реализацию `DatabaseReadinessCheck : IHealthCheck`.

```csharp
builder.Services.AddHealthChecks()
    .AddCheck<DatabaseReadinessCheck>("database", tags: new[] { "ready" });

// After builder.Build():
app.MapHealthChecks("/health/live", new HealthCheckOptions
{
    Predicate = _ => false
});
app.MapHealthChecks("/health/ready", new HealthCheckOptions
{
    Predicate = registration => registration.Tags.Contains("ready")
});
```

Используется `Microsoft.AspNetCore.Diagnostics.HealthChecks`. Реализация DatabaseReadinessCheck опущена: она должна проверять действительно необходимую возможность работы, учитывать отмену и иметь ограниченное время выполнения. В liveness выбран пустой набор проверок: endpoint проверяет возможность HTTP-ответа, не наличие любых deadlock. Readiness включает только отмеченные проверки.

Проверка поведения: без БД ready возвращает неуспех, live продолжает отвечать. Kubernetes использует эти endpoints с собственными порогами. Доступ к диагностическим маршрутам ограничивают конфигурацией окружения; подробности соединений наружу не выводят.

## См. также

- [Общие гарантии probes](../../../architecture/microservices/07-observability.md#health-checks).
- [Deployment](08-deployment.md) — настройки контейнера.

---

← [Service Discovery и API Gateway: практика C#/.NET](06-gateway-discovery.md) · [Оглавление раздела](README.md) · [Deployment: практика C#/.NET](08-deployment.md) →

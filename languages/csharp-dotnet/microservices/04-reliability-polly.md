[Главная](../../../README.md) → [C#/.NET](../README.md) → [Микросервисы](README.md) → Reliability и Polly: практика C#/.NET

# Reliability и Polly: практика C#/.NET

> Покажи область жизни политик, порядок композиции и границы отмены, а не только вызов Retry.

[Общая теория](../../../architecture/microservices/04-reliability.md).

## Содержание

- [Зависимости и область примера](#зависимости-и-область-примера)
- [Circuit Breaker](#circuit-breaker)
- [Retry с Exponential Backoff и Jitter](#retry-с-exponential-backoff-и-jitter)
- [Bulkhead (Переборка)](#bulkhead-переборка)
- [Timeout](#timeout)
- [Fallback](#fallback)
- [Проверка поведения](#проверка-поведения)

## Зависимости и область примера

Ниже используется **legacy Policy API v7**, доступное также в пакете `Polly` 8. Это не новый `ResiliencePipeline` API. Контекст приложения — .NET 8. Фрагменты настройки проверены с **Polly 7.2.4**; именно эта версия задаёт воспроизведённый здесь legacy API. Проверка совместимости всех patch-версий Polly 8 не выполнялась. `Polly.Core` без legacy API не является прямой заменой.

Политики создаются один раз для выбранной зависимости и переиспользуются, а не создаются внутри каждого запроса. Это особенно важно для состояния circuit breaker и лимита bulkhead. Фрагменты используют `Polly`, `Polly.Timeout`, `Polly.CircuitBreaker`, `System.Net`; переменные ниже относятся к одному месту настройки.

## Circuit Breaker

```csharp
var breaker = Policy<HttpResponseMessage>
    .Handle<HttpRequestException>()
    .Or<TimeoutRejectedException>()
    .OrResult(response => (int)response.StatusCode >= 500)
    .CircuitBreakerAsync(5, TimeSpan.FromSeconds(30));
```

Здесь пять обрабатываемых неуспешных исходов подряд открывают circuit на выбранный период. Это учебные параметры. Breaker не считает каждую бизнес-ошибку доказательством отказа Payment. Открытый circuit даёт локальное исключение; не добавляй его автоматически в бесконечный retry.

## Retry с Exponential Backoff и Jitter

Пример предназначен для GET без изменения бизнес-состояния:

```csharp
var retry = Policy<HttpResponseMessage>
    .Handle<HttpRequestException>()
    .Or<TimeoutRejectedException>()
    .OrResult(response => response.StatusCode == HttpStatusCode.ServiceUnavailable)
    .WaitAndRetryAsync(
        retryCount: 2,
        sleepDurationProvider: attempt => TimeSpan.FromMilliseconds(
            50 * Math.Pow(2, attempt - 1) + Random.Shared.Next(0, 25)),
        onRetry: (outcome, delay, attempt, context) =>
        {
            outcome.Result?.Dispose();
        });
```

Две повторные попытки — до трёх обращений всего. Отброшенный response освобождается до повтора, итоговый освобождает вызывающий код. Для HTTP 429/Retry-After нужна отдельная согласованная политика; этот пример её не реализует. Для POST сначала проверяются ключ идемпотентности и серверный контракт.

## Bulkhead (Переборка)

```csharp
var bulkhead = Policy.BulkheadAsync<HttpResponseMessage>(
    maxParallelization: 10,
    maxQueuingActions: 20);
```

Это ограничение одного переиспользуемого экземпляра политики, не всех реплик сервиса. При заполнении очереди политика отклоняет новую работу. Помещение bulkhead снаружи retry удерживает слот на весь набор попыток, включая паузы; другая композиция имеет другую область ограничения.

## Timeout

```csharp
var perAttempt = Policy.TimeoutAsync<HttpResponseMessage>(
    TimeSpan.FromMilliseconds(250), TimeoutStrategy.Optimistic);
var pipeline = Policy.WrapAsync(bulkhead, retry, breaker, perAttempt);

// Run in the request handler; http is a configured, reused HttpClient.
using var budget = CancellationTokenSource.CreateLinkedTokenSource(ct);
budget.CancelAfter(TimeSpan.FromSeconds(1));
using var response = await pipeline.ExecuteAsync(
    token => http.GetAsync("/status", token), budget.Token);
response.EnsureSuccessStatusCode();
```

Политика timeout находится внутри retry и ограничивает попытку; внешний токен ограничивает очередь, паузы и попытки вместе при кооперативной отмене. `HttpClient.Timeout` настраивается согласованно, иначе он добавит отдельную границу и другой вид исключения. Делегат обязан использовать полученный token. Такой timeout не гарантирует остановку удалённой операции.

## Fallback

Для небизнес-критичного чтения можно отобразить временную недоступность явно:

```csharp
public enum Availability { Available, Unavailable, Unknown }

// At the application boundary, around the configured call:
try
{
    return await ReadAvailabilityAsync(ct);
}
catch (BrokenCircuitException)
{
    return Availability.Unknown;
}
catch (TimeoutRejectedException)
{
    return Availability.Unknown;
}
```

`ReadAvailabilityAsync` — код приложения, который использует настроенный вызов; он здесь не определён. Это адаптация ограниченного набора технических исходов к контракту, не универсальное подавление ошибок. Отмена пользователем не перехватывается. Для платежа Unknown требует дальнейшего выяснения статуса, а не подтверждения оплаты.

## Проверка поведения

При адаптации проверь: успешный GET без повторов; 503 и последующий успех; общий deadline; открытие и восстановление circuit; отклонение переполненной очереди; отмену через token. Код настройки не проверяет автоматически правильность параметров для реального downstream.

---

← [Паттерны данных: практика C#/.NET](03-data-patterns.md) · [Оглавление раздела](README.md) · [Saga и Outbox: практика C#/.NET](05-saga-outbox.md) →

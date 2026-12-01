[Главная](../../../README.md) → [C#/.NET](../README.md) → [Принципы программирования и паттерны в C#/.NET](README.md) → GoF: структурные паттерны: практика C#/.NET

# GoF: структурные паттерны: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../fundamentals/programming-principles/05-gof-structural.md).

[Общая теория](../../../fundamentals/programming-principles/05-gof-structural.md) · [Раздел](README.md)

Примеры реализации и особенности платформы. Фрагменты иллюстрируют механизмы; используемые версии и ограничения сохранены из исходных материалов.

Контекст: базовые примеры ориентированы на C# 12/.NET 8; предметные типы, DI-регистрации и инфраструктура местами опущены. Независимые фрагменты не являются одним готовым приложением.

## Содержание

- [Adapter](#adapter)
- [Decorator](#decorator)
- [Facade](#facade)
- [Proxy](#proxy)

## Adapter

Преобразует интерфейс класса в другой интерфейс, который ожидает клиент. Позволяет работать вместе классам с несовместимыми интерфейсами.

```mermaid
classDiagram
    class ITarget {
        <<interface>>
        +Request() string
    }
    class Adaptee { +SpecificRequest() string }
    class Adapter {
        -Adaptee _adaptee
        +Request() string
    }
    ITarget <|.. Adapter
    Adapter --> Adaptee : adapts
```

```csharp
// Старая система логирования с несовместимым интерфейсом
public class LegacyLogger
{
    public void WriteLog(string severity, string text, DateTime timestamp) =>
        Console.WriteLine($"[{timestamp:O}] [{severity}] {text}");
}

public interface IAppLogger
{
    void Log(string message);
}

public class LegacyLoggerAdapter : IAppLogger
{
    private readonly LegacyLogger _legacy;
    public LegacyLoggerAdapter(LegacyLogger legacy) => _legacy = legacy;

    public void Log(string message) =>
        _legacy.WriteLog("INFO", message, DateTime.UtcNow);
}
```

Когда использовать: интеграция со сторонним API, миграция со старой системы, обёртка над legacy-кодом.

## Decorator

Динамически добавляет объекту новое поведение, оборачивая его в объект-декоратор с тем же интерфейсом.

```mermaid
classDiagram
    class IMessageSender {
        <<interface>>
        +Send(string message)
    }
    class BasicSender { +Send(string message) }
    class Base64EncodingDecorator {
        -IMessageSender _inner
        +Send(string message)
    }
    class LoggingDecorator {
        -IMessageSender _inner
        +Send(string message)
    }
    IMessageSender <|.. BasicSender
    IMessageSender <|.. Base64EncodingDecorator
    IMessageSender <|.. LoggingDecorator
    Base64EncodingDecorator --> IMessageSender : wraps
    LoggingDecorator --> IMessageSender : wraps
```

```csharp
public interface IMessageSender
{
    void Send(string message);
}

public class BasicSender : IMessageSender
{
    public void Send(string message) => Console.WriteLine($"Sending: {message}");
}

public class LoggingDecorator : IMessageSender
{
    private readonly IMessageSender _inner;
    public LoggingDecorator(IMessageSender inner) => _inner = inner;

    public void Send(string message)
    {
        Console.WriteLine($"LOG: About to send message of length {message.Length}");
        _inner.Send(message);
    }
}

public class Base64EncodingDecorator : IMessageSender
{
    private readonly IMessageSender _inner;
    public Base64EncodingDecorator(IMessageSender inner) => _inner = inner;

    public void Send(string message)
    {
        var encoded = Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes(message));
        _inner.Send(encoded);
    }
}

// Композиция декораторов
IMessageSender sender = new LoggingDecorator(
    new Base64EncodingDecorator(
        new BasicSender()));

sender.Send("hello");
// LOG: About to send message of length 5
// Sending: aGVsbG8=
```

В .NET: `Stream` → `BufferedStream` → `GZipStream` — классический Decorator. `HttpClient` + `DelegatingHandler` — Decorator для HTTP-запросов.

Когда использовать: нужно добавить поведение (логирование, кеширование, валидация), не меняя исходный класс.

Base64EncodingDecorator выполняет обратимое кодирование, а не шифрование: у него нет ключа и конфиденциальности. Пример показывает композицию вызовов. Порядок Logging/Encoding меняет наблюдаемую длину сообщения; правила журналирования и ошибки определяют отдельно.

## Facade

Предоставляет **упрощённый интерфейс** к сложной подсистеме. Скрывает детали взаимодействия множества классов за одним вызовом.

```mermaid
classDiagram
    class OrderFacade { +PlaceOrder(OrderRequest request) OrderResult }
    class InventoryService { +Reserve(string sku, int quantity) bool }
    class PaymentService { +Charge(string token, decimal amount) bool }
    class ShippingService { +Schedule(Address address) string }

    OrderFacade --> InventoryService
    OrderFacade --> PaymentService
    OrderFacade --> ShippingService
```

```csharp
public class OrderFacade
{
    private readonly InventoryService _inventory;
    private readonly PaymentService _payment;
    private readonly ShippingService _shipping;

    public OrderFacade(InventoryService inventory, PaymentService payment, ShippingService shipping)
    {
        _inventory = inventory;
        _payment = payment;
        _shipping = shipping;
    }

    public OrderResult Place(OrderRequest request)
    {
        var reserved = _inventory.Reserve(request.Sku, request.Quantity);
        if (!reserved) return OrderResult.Fail("Out of stock");

        var charged = _payment.Charge(request.PaymentToken, request.Amount);
        if (!charged) return OrderResult.Fail("Payment declined");

        var tracking = _shipping.Schedule(request.Address);
        return OrderResult.Ok(tracking);
    }
}
```

Когда использовать: сложная подсистема с множеством взаимодействующих классов, и клиенту не нужно знать все детали.

Place в OrderFacade — неполная оркестрация: при неуспешной оплате резерв остаётся, при сбое доставки может уже существовать платёж. Нужны явная политика компенсаций и проверка повторной операции; фасад сам не обеспечивает транзакцию.

## Proxy

Подставной объект, контролирующий доступ к реальному объекту. Имеет тот же интерфейс, но добавляет слой логики (кеширование, ленивая загрузка, контроль доступа).

```mermaid
classDiagram
    class IFileReader {
        <<interface>>
        +Read(string path) string
    }
    class FileReader { +Read(string path) string }
    class CachingProxy {
        -IFileReader _real
        -Dictionary _cache
        +Read(string path) string
    }
    IFileReader <|.. FileReader
    IFileReader <|.. CachingProxy
    CachingProxy --> IFileReader : delegates to
```

```csharp
public interface IFileReader
{
    string Read(string path);
}

public class FileReader : IFileReader
{
    public string Read(string path) => File.ReadAllText(path);
}

public class CachingFileProxy : IFileReader
{
    private readonly IFileReader _real;
    private readonly Dictionary<string, string> _cache = new();

    public CachingFileProxy(IFileReader real) => _real = real;

    public string Read(string path)
    {
        if (_cache.TryGetValue(path, out var cached)) return cached;

        var content = _real.Read(path);
        _cache[path] = content;
        return content;
    }
}
```

Виды Proxy:
- **Virtual Proxy** — ленивая инициализация (`Lazy<T>`)
- **Protection Proxy** — проверка доступа перед делегированием
- **Caching Proxy** — как в примере выше
- **Remote Proxy** — скрывает сетевое взаимодействие (gRPC client)

Когда использовать: нужно контролировать доступ к дорогому или удалённому ресурсу.

---

← [GoF: порождающие паттерны: практика C#/.NET](04-gof-creational.md) · [Оглавление раздела](README.md) · [GoF: поведенческие паттерны: практика C#/.NET](06-gof-behavioral.md) →

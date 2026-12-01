[Главная](../../../README.md) → [C#/.NET](../README.md) → [Принципы программирования и паттерны в C#/.NET](README.md) → GoF: порождающие паттерны: практика C#/.NET

# GoF: порождающие паттерны: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../fundamentals/programming-principles/04-gof-creational.md).

[Общая теория](../../../fundamentals/programming-principles/04-gof-creational.md) · [Раздел](README.md)

Примеры реализации и особенности платформы. Фрагменты иллюстрируют механизмы; используемые версии и ограничения сохранены из исходных материалов.

Контекст: базовые примеры ориентированы на C# 12/.NET 8; предметные типы, DI-регистрации и инфраструктура местами опущены. Независимые фрагменты не являются одним готовым приложением.

## Содержание

- [Singleton](#singleton)
- [Factory Method / Abstract Factory](#factory-method--abstract-factory)
- [Builder](#builder)
- [Prototype](#prototype)
- [Границы учебных примеров](#границы-учебных-примеров)
- [Подводные камни](#подводные-камни)

## Singleton

Гарантирует, что у класса существует **ровно один экземпляр**, и предоставляет глобальную точку доступа к нему.

Когда использовать: логгер, конфигурация, пул соединений — объекты, которые дорого создавать и бессмысленно дублировать.

```mermaid
classDiagram
    class Singleton {
        -static Singleton _instance
        -Singleton()
        +static Singleton Instance
        +DoWork()
    }
```

Thread-safe реализации в .NET:

```csharp
// Вариант 1: Lazy<T> — рекомендуемый
public sealed class ConnectionPool
{
    private static readonly Lazy<ConnectionPool> _lazy = new(() => new ConnectionPool());
    public static ConnectionPool Instance => _lazy.Value;

    private ConnectionPool() { /* expensive initialization */ }

    public DbConnection Acquire() => /* ... */ null!;
}

// Вариант 2: static readonly field — CLR гарантирует thread-safety инициализации типа
public sealed class AppConfig
{
    public static readonly AppConfig Instance = new();
    private AppConfig() { }
}
```

В реальном .NET-коде `IServiceCollection.AddSingleton<T>()` — DI-контейнер сам управляет lifetime, классический Singleton-паттерн руками нужен редко.

Потокобезопасная инициализация Lazy не делает методы созданного объекта потокобезопасными. AddSingleton задаёт lifetime внутри данного ServiceProvider, не всего кластера; singleton не должен захватывать scoped DbContext.

Нюанс: Singleton — это глобальное состояние. Затрудняет тестирование (нельзя подменить в юнит-тесте без DI). Везде, где можно, предпочтительнее DI с `Singleton` lifetime.

## Factory Method / Abstract Factory

**Factory Method** — определяет интерфейс для создания объекта, но позволяет подклассам решать, какой класс создавать.
**Abstract Factory** — предоставляет интерфейс для создания **семейств** связанных объектов.

```mermaid
classDiagram
    class INotificationFactory {
        <<interface>>
        +Create(string type) INotification
    }
    class EmailFactory { +Create(string type) INotification }
    class SmsFactory { +Create(string type) INotification }
    class INotification {
        <<interface>>
        +Send(string message)
    }
    class EmailNotification { +Send(string message) }
    class SmsNotification { +Send(string message) }

    INotificationFactory <|.. EmailFactory
    INotificationFactory <|.. SmsFactory
    INotification <|.. EmailNotification
    INotification <|.. SmsNotification
    EmailFactory ..> EmailNotification : creates
    SmsFactory ..> SmsNotification : creates
```

```csharp
public static class NotificationFactory // Simple factory; not the subclass-based GoF Factory Method.
{
    public static INotification Create(string channel) => channel switch
    {
        "email" => new EmailNotification(),
        "sms" => new SmsNotification(),
        "push" => new PushNotification(),
        _ => throw new ArgumentException($"Unknown channel: {channel}", nameof(channel))
    };
}

// Abstract Factory — семейства объектов
public interface IUiFactory
{
    IButton CreateButton();
    ITextBox CreateTextBox();
}

public class WindowsUiFactory : IUiFactory
{
    public IButton CreateButton() => new WindowsButton();
    public ITextBox CreateTextBox() => new WindowsTextBox();
}

public class MacUiFactory : IUiFactory
{
    public IButton CreateButton() => new MacButton();
    public ITextBox CreateTextBox() => new MacTextBox();
}
```

Когда использовать: создание объекта содержит логику выбора типа, или нужно гарантировать совместимость создаваемых объектов (Abstract Factory — `WindowsUiFactory` никогда не создаст `MacButton`).

## Builder

Разделяет конструирование сложного объекта от его представления. Позволяет создавать объект по шагам.

```mermaid
classDiagram
    class QueryBuilder {
        -string _table
        -List~string~ _conditions
        -string _order
        +From(string table) QueryBuilder
        +Where(string condition) QueryBuilder
        +OrderBy(string column) QueryBuilder
        +Build() string
    }
```

```csharp
public class QueryBuilder
{
    private string _table = string.Empty;
    private readonly List<string> _conditions = new();
    private string _order = string.Empty;

    public QueryBuilder From(string table)
    {
        _table = table;
        return this;
    }

    public QueryBuilder Where(string condition)
    {
        _conditions.Add(condition);
        return this;
    }

    public QueryBuilder OrderBy(string column)
    {
        _order = column;
        return this;
    }

    public string Build()
    {
        var query = $"SELECT * FROM {_table}";
        if (_conditions.Count > 0)
            query += " WHERE " + string.Join(" AND ", _conditions);
        if (!string.IsNullOrEmpty(_order))
            query += $" ORDER BY {_order}";
        return query;
    }
}
```

Usage: `new QueryBuilder().From("users").Where("age > 18").OrderBy("name").Build()`.

В .NET: `IHostBuilder`, `IServiceCollection`, `StringBuilder`, `IConfigurationBuilder` — Builder повсюду.

Когда использовать: объект с большим количеством параметров, многие опциональны. Телескопический конструктор (10 параметров) — сигнал, что нужен Builder.

## Prototype

Создание новых объектов путём **клонирования** существующего прототипа, а не через `new`.

```mermaid
classDiagram
    class IPrototype {
        <<interface>>
        +Clone() IPrototype
    }
    class Document {
        +string Title
        +List~string~ Sections
        +Clone() Document
    }
    IPrototype <|.. Document
```

```csharp
public class Document : ICloneable
{
    public string Title { get; set; } = string.Empty;
    public List<string> Sections { get; set; } = new();

    public Document Clone()
    {
        return new Document
        {
            Title = Title,
            Sections = new List<string>(Sections) // Independent list; string elements are immutable.
        };
    }

    object ICloneable.Clone() => Clone();
}
```

Нюанс: `MemberwiseClone()` (встроен в `object`) делает **shallow copy** — для value types копирует значение, для reference types копирует ссылку. Без ручной обработки коллекций/вложенных объектов оригинал и клон делят одни и те же данные.

Когда использовать: создание объекта дорого (загрузка из БД, тяжёлое вычисление), а нужен «такой же, но чуть другой».

## Границы учебных примеров

Acquire в ConnectionPool — заглушка иллюстрации lifetime, не реализация пула. QueryBuilder только склеивает строки: не передавай в него пользовательский ввод; для SQL используют параметры значений и проверенные правила имён. Build не проверяет обязательную таблицу — это намеренно неполный механизм, а не production query API.

Clone создаёт отдельный List<string>; строки разделяются безопасно как immutable значения. Для списка изменяемых объектов потребовался бы контракт копирования самих элементов. ICloneable не определяет deep/shallow semantics, поэтому публичный именованный метод копирования с описанным контрактом яснее. Пример сохранён как иллюстрация, а не рекомендация ICloneable для публичного API.

## Подводные камни

- Singleton руками вместо DI `AddSingleton<T>()` — теряется тестируемость и явность зависимостей, объект превращается в скрытое глобальное состояние.
- Simple factory со switch допустима для закрытого набора; точку расширения выбирают по реальной потребности.
- Prototype без осознанного deep/shallow copy — самая частая причина «клон меняет оригинал», когда забывают клонировать вложенные коллекции/объекты.
- Инварианты результата Builder защищают неизменяемостью либо проверяемыми операциями изменения.

---

← [GRASP: практика C#/.NET](03-grasp.md) · [Оглавление раздела](README.md) · [GoF: структурные паттерны: практика C#/.NET](05-gof-structural.md) →

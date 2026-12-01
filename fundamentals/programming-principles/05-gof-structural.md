[Главная](../../README.md) → [Фундамент](../README.md) → [Принципы программирования и паттерны](README.md) → GoF: структурные паттерны

# GoF: структурные паттерны

> Как объекты и классы компонуются в более крупные структуры: Adapter, Decorator, Facade, Proxy. Различаются намерением, контрактом и областью координации; Facade может объединять несколько объектов.

## Содержание

- [Adapter](#adapter)
- [Decorator](#decorator)
- [Facade](#facade)
- [Proxy](#proxy)
- [Один сценарий — разные роли](#один-сценарий--разные-роли)
- [Composite и другие способы композиции](#composite-и-другие-способы-композиции)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)
- [Реализация](#реализация)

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
    class EncryptingDecorator {
        -IMessageSender _inner
        +Send(string message)
    }
    class LoggingDecorator {
        -IMessageSender _inner
        +Send(string message)
    }
    IMessageSender <|.. BasicSender
    IMessageSender <|.. EncryptingDecorator
    IMessageSender <|.. LoggingDecorator
    EncryptingDecorator --> IMessageSender : wraps
    LoggingDecorator --> IMessageSender : wraps
```

Когда использовать: нужно добавить поведение (логирование, кеширование, валидация), не меняя исходный класс.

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

Когда использовать: сложная подсистема с множеством взаимодействующих классов, и клиенту не нужно знать все детали.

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

Когда использовать: нужно контролировать доступ к дорогому или удалённому ресурсу.

## Один сценарий — разные роли

Сервис читает документ из внешнего хранилища. Adapter переводит наш DocumentId в формат SDK и сопоставляет его ошибки с нашим контрактом. Proxy проверяет доступ и управляет дорогим открытием. Decorator измеряет длительность того же Read. Facade предоставляет более крупную операцию «подготовить пакет документов», координируя чтение, преобразование и упаковку.

Порядок обёрток важен. Кеш перед проверкой прав может вернуть результат без нужной проверки; retry вокруг неидемпотентной операции может повторить эффект. Сначала задают ожидаемое поведение цепочки и правила отказа, затем собирают объекты. [Примеры обёрток C#](../../languages/csharp-dotnet/design/05-gof-structural.md#decorator).

Facade не даёт атомарность распределённым вызовам: успешный резерв и неуспешная оплата требуют решения о компенсации. Простое имя PlaceOrder не превращает эти действия в одну транзакцию.

## Composite и другие способы композиции

Composite полезен для дерева «папка — документ», где клиент одинаково запрашивает размер отдельного документа и суммы вложенных элементов. Нужно определить, допустимы ли циклы, как считаются общие узлы и кто владеет детьми; единый интерфейс не отменяет различия возможностей листа и контейнера.

Bridge отделяет две независимо меняющиеся оси, например вид отчёта и механизм его вывода. Flyweight разделяет повторяющиеся данные между множеством объектов, оставляя изменяемый контекст снаружи. Это решения разных проблем: дерево, независимые измерения и повторяющееся состояние. Не всякая композиция объектов требует одного из этих названий.

## Подводные камни

- Adapter, Decorator и Proxy могут выглядеть похожими обёртками — их путают. Разница в **намерении**: Adapter меняет интерфейс под клиента, Decorator добавляет поведение поверх того же интерфейса, Proxy контролирует доступ к тому же интерфейсу.
- Facade, который начинают использовать как единственную точку входа для *любой* логики — постепенно превращается в God Object, если внутрь начинают заносить бизнес-правила вместо оркестрации вызовов подсистем.
- Caching Proxy без инвалидации кеша — данные устаревают молча, симптом всплывает не сразу.
- Цепочка из множества Decorator'ов усложняет отладку: логика распределена по N маленьких классов, стектрейс не даёт единой точки, где искать баг.

## См. также

- [GoF: порождающие паттерны](04-gof-creational.md)
- [GoF: поведенческие паттерны](06-gof-behavioral.md)
- [Антипаттерны](07-antipatterns.md)

## Реализация

[Примеры на C#/.NET](../../languages/csharp-dotnet/design/05-gof-structural.md).

---

← [GoF: порождающие паттерны](04-gof-creational.md) · [Оглавление раздела](README.md) · [GoF: поведенческие паттерны](06-gof-behavioral.md) →

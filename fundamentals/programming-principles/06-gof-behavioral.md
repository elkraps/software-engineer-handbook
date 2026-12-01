[Главная](../../README.md) → [Фундамент](../README.md) → [Принципы программирования и паттерны](README.md) → GoF: поведенческие паттерны

# GoF: поведенческие паттерны

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

## Содержание

- [Strategy](#strategy)
- [Observer](#observer)
- [Command](#command)
- [Template Method](#template-method)
- [Mediator](#mediator)
- [Chain of Responsibility](#chain-of-responsibility)
- [State: допустимые переходы вместо независимых флагов](#state-допустимые-переходы-вместо-независимых-флагов)
- [Iterator: обход без раскрытия хранения](#iterator-обход-без-раскрытия-хранения)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)
- [Реализация](#реализация)

## Strategy

Определяет семейство алгоритмов, инкапсулирует каждый и делает их взаимозаменяемыми.

```mermaid
classDiagram
    class ICompressor {
        <<interface>>
        +Compress(byte[] data) byte[]
    }
    class GzipCompressor { +Compress(byte[] data) byte[] }
    class BrotliCompressor { +Compress(byte[] data) byte[] }
    class FileProcessor {
        -ICompressor _compressor
        +Process(string path)
    }
    ICompressor <|.. GzipCompressor
    ICompressor <|.. BrotliCompressor
    FileProcessor --> ICompressor : uses
```

Когда использовать: несколько вариантов алгоритма, выбор делается в runtime. Strategy — это OCP в действии (см. [SOLID](02-solid.md)).

Для двух перевозчиков стратегия принимает маршрут и вес, возвращает рассчитанную стоимость и ограничения. Общий алгоритм оформления не знает формулу каждого. Подмена стратегии допустима лишь в рамках согласованного контракта: ошибка недоступного тарифа не должна превращаться в стоимость ноль.

## Observer

Управляй временем жизни подписки: долгоживущий источник уведомлений не должен удерживать уже ненужных подписчиков.

Определяет зависимость «один ко многим» — когда один объект меняет состояние, все зависимые уведомляются автоматически.

```mermaid
classDiagram
    class IObserver {
        <<interface>>
        +Update(string message)
    }
    class Subject {
        -List~IObserver~ _observers
        +Subscribe(IObserver observer)
        +Unsubscribe(IObserver observer)
        +Notify(string message)
    }
    class EmailSubscriber { +Update(string message) }
    class SmsSubscriber { +Update(string message) }

    Subject --> IObserver : notifies
    IObserver <|.. EmailSubscriber
    IObserver <|.. SmsSubscriber
```

Когда использовать: уведомление нескольких компонентов о событии без жёсткой связи между ними.

Уведомление об изменении цены не определяет само по себе порядок обработчиков, изоляцию их ошибок или доставку после падения процесса. Для локальной подписки решают, прекращает ли ошибка одного наблюдателя остальные вызовы. Для надёжной межпроцессной доставки нужны отдельные средства; Observer не становится брокером сообщений от наличия Subscribe.

## Command

Инкапсулирует запрос как объект, позволяя параметризовать клиентов разными запросами, ставить запросы в очередь и поддерживать отмену.

```mermaid
classDiagram
    class ICommand {
        <<interface>>
        +Execute()
        +Undo()
    }
    class AddTextCommand {
        -Document _document
        -string _text
        +Execute()
        +Undo()
    }
    class CommandHistory {
        -Stack~ICommand~ _history
        +Push(ICommand command)
        +Pop() ICommand
    }
    ICommand <|.. AddTextCommand
    CommandHistory --> ICommand : stores
```

Когда использовать: undo/redo, очереди задач, логирование операций, транзакции.

Команда «добавить текст» хранит текст и адресата; отмена удаляет именно своё последнее изменение. Она корректна в истории с обратным порядком Undo и без посторонних изменений документа. Для оплаты Undo не стирает факт списания: возврат — отдельная операция со своими ошибками. Очередь команд требует явно решить дубликаты и неизвестный результат выполнения.

## Template Method

Определяет **скелет алгоритма** в базовом классе, делегируя отдельные шаги подклассам. Подклассы переопределяют шаги, не меняя общую структуру.

```mermaid
classDiagram
    class DataProcessor {
        +Process()*
        #Read() string*
        #Transform(string data) string*
        #Save(string data)*
    }
    class CsvProcessor {
        #Read() string
        #Transform(string data) string
        #Save(string data)
    }
    DataProcessor <|-- CsvProcessor
```

Когда использовать: одинаковая структура алгоритма, но разные реализации шагов. Отличие от Strategy: Template Method работает через **наследование**, Strategy — через **композицию**.

## Mediator

Посредник уменьшает прямые связи между участниками, но сам может стать центром несвязанных обязанностей. Используй его там, где координация действительно сложна.

Определяет объект, инкапсулирующий **взаимодействие** между множеством объектов. Вместо прямых ссылок друг на друга объекты общаются через посредника.

Когда использовать: сложная координация участников или общие этапы обработки запросов.

## Chain of Responsibility

Передаёт запрос по цепочке обработчиков. Каждый решает: обработать запрос или передать дальше.

```mermaid
classDiagram
    class Handler {
        <<abstract>>
        #Handler _next
        +SetNext(Handler next) Handler
        +Handle(Request request)*
    }
    class AuthHandler { +Handle(Request request) }
    class LoggingHandler { +Handle(Request request) }

    Handler <|-- AuthHandler
    Handler <|-- LoggingHandler
    Handler --> Handler : _next
```

В распространённой модели middleware — звено цепочки: может обработать запрос (вернуть ответ, не вызывая `next`) или передать дальше. Middleware выполняется в порядке регистрации, код после вызова next разворачивается в обратном порядке, если выполнение дошло до него; short circuit и исключения меняют путь.

Когда использовать: обработка запросов с переменным набором шагов, middleware, валидация с несколькими уровнями.

## State: допустимые переходы вместо независимых флагов

Для заказа флаги paid, shipped и cancelled допускают противоречивые комбинации. Именованные состояния и события делают правило явным:

| Состояние | Событие | Результат |
|---|---|---|
| Draft | Confirm | Confirmed |
| Confirmed | Ship | Shipped |
| Draft или Confirmed | Cancel | Cancelled |
| Shipped | Cancel | Отказ без изменения состояния |

Таблица — авторская учебная модель, где оплата вынесена за рамки. Для малого числа правил достаточно значения состояния и проверяемого перехода. Объекты State нужны, когда каждому состоянию соответствует существенное собственное поведение; класс на строку таблицы заранее не требуется. Параллельные команды дополнительно согласуют блокировкой/версией, а не одним enum. [Реализация C#](../../languages/csharp-dotnet/design/06-gof-behavioral.md#state-и-проверяемые-переходы).

## Iterator: обход без раскрытия хранения

Клиент запрашивает следующий элемент последовательности, не зная, лежат ли элементы в массиве, дереве или формируются по мере обхода. Контракт должен определить порядок, допустимость повторного обхода, ошибки и реакцию на изменение источника. Ленивый обход не означает snapshot: повторное перечисление может снова выполнить работу и получить другие значения. [Коллекции и IEnumerable в .NET](../../languages/csharp-dotnet/design/07-collections.md).

## Подводные камни

Избыточное число шагов Template Method делает иерархию хрупкой. Паттерн Mediator не требует обязательного использования отдельной библиотеки.

## См. также

- [GRASP](03-grasp.md) — Polymorphism-принцип как основа Strategy
- [GoF: структурные паттерны](05-gof-structural.md)
- [Антипаттерны](07-antipatterns.md)

## Реализация

[Примеры на C#/.NET](../../languages/csharp-dotnet/design/06-gof-behavioral.md).

---

← [GoF: структурные паттерны](05-gof-structural.md) · [Оглавление раздела](README.md) · [Антипаттерны ООП и проектирования](07-antipatterns.md) →

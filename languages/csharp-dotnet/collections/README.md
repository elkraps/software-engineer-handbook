[Главная](../../../README.md) → [C# и .NET](../README.md) → Коллекции в .NET: устройство и выбор

# Коллекции в .NET: устройство и выбор

Практика C# 12/.NET 8: публичные контракты, основные операции, устройство и ограничения. [Общая теория структур данных](../../../fundamentals/data-structures/README.md) читается отдельно.

## Порядок чтения

1. [Интерфейсы коллекций и перечисление](01-interfaces-enumeration.md) — Контракты параметров, foreach, ленивые запросы и материализация.
2. [Массивы и `List<T>`: capacity и копирование](02-arrays-list.md) — Внутренний массив, Count, Capacity и поверхностные копии.
3. [`LinkedList<T>`, `Queue<T>` и `Stack<T>`](03-linkedlist-queue-stack.md) — Операции с узлами, FIFO и LIFO.
4. [`Dictionary<TKey,TValue>` и `HashSet<T>`](04-dictionary-hashset.md) — Поиск, уникальность, коллизии и частоты.
5. [Equality, hashing и comparers](05-equality-comparers.md) — Составные ключи, строки и согласованность equality/hash.
6. [SortedDictionary, SortedList и SortedSet](06-sorted-collections.md) — Деревья, отсортированные массивы и представления диапазонов.
7. [`PriorityQueue<TElement,TPriority>`](07-priority-queue.md) — Min-heap, равные приоритеты и top-k.
8. [Read-only, immutable и frozen-коллекции](08-readonly-immutable-frozen.md) — Обёртки, версии, structural sharing и справочники для чтения.

## Версии и примеры

В каждой статье один самостоятельный C#-пример для консольного проекта `net8.0` с C# 12, implicit usings и nullable. Программы не требуют внешних NuGet-пакетов. Ожидаемый вывод описан рядом с кодом; каждый блок запускается отдельно.

Внутреннее устройство сверено с исходниками `dotnet/runtime` в теге `v8.0.0`. Это объяснение конкретной реализации, а не дополнительная гарантия API. Ссылки Microsoft Learn используют `view=net-8.0`; некоторые страницы могут показывать общую документацию нескольких версий. Источники проверены 7 декабря 2026 года.

## Связанные материалы

- [Прежний обзор коллекций](../design/07-collections.md) — связи с интерфейсами и принципами проектирования.
- [Concurrent-коллекции](../synchronization/07-concurrent-collections.md) — отдельные операции, фабрики, producer-consumer и координация.
- [LINQ](../data-access/01-linq-core.md) — IEnumerable, IQueryable и deferred execution.
- [CLR и память](../clr/README.md) — представление значений, ссылок и аллокации.

Concurrent-коллекции здесь не пересказываются. [Span, Memory, stackalloc, ArrayPool и Pipelines](../buffers/README.md) разобраны в отдельной серии о владении и времени жизни. Unsafe-доступ не входит в её рамки.

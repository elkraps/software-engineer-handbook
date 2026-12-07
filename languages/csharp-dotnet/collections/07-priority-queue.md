[Главная](../../../README.md) → [C# и .NET](../README.md) → [Коллекции](README.md) → `PriorityQueue<TElement,TPriority>`

# `PriorityQueue<TElement,TPriority>`

> PriorityQueue извлекает элемент с минимальным приоритетом по comparer, не сортируя весь набор для каждого запроса.

## Содержание

- [Контракт и устройство](#контракт-и-устройство)
- [Основные операции](#основные-операции)
- [Пример стабильного порядка](#пример-стабильного-порядка)
- [Обновление приоритетов и отмена](#обновление-приоритетов-и-отмена)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Контракт и устройство

`PriorityQueue<TElement,TPriority>` доступна начиная с .NET 6; здесь используется API .NET 8. Она реализована как массивная четырёхпутная min-heap: у узла до четырёх детей. Это отличается от учебной бинарной кучи, но сохраняет идею частичного порядка. Для равных приоритетов FIFO не гарантируется. Источник: [Microsoft: PriorityQueue](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.priorityqueue-2?view=net-8.0).

`TElement` и `TPriority` разделены. Сравнивается приоритет, а не полезная нагрузка. Меньший срок исполнения можно передать как меньший приоритет; «большее число означает важнее» потребует обратного comparer.

## Основные операции

| Операция | Назначение | Стоимость для массивной кучи |
|---|---|---|
| Enqueue | Добавить элемент с приоритетом | O(log n) амортизированно; рост буфера отдельно O(n) |
| Peek / TryPeek | Посмотреть следующий | O(1) |
| Dequeue / TryDequeue | Забрать следующий | O(log n) |
| EnqueueDequeue | Добавить и вернуть минимум | O(log n), возможен быстрый путь |
| UnorderedItems | Перечислить содержимое | Обход без сортировки |

`TryDequeue` отдаёт и элемент, и приоритет; `false` означает пустоту. Конструктор по готовому набору пар использует построение кучи; не требуется вручную выполнять n отдельных вставок. `EnqueueDequeue` при подходящем новом минимуме может вернуть именно новый элемент, не сохранив его в очереди.

## Пример стабильного порядка

Второй компонент приоритета задаёт порядок поступления при одинаковой срочности. ValueTuple сравнивается лексикографически.

```csharp
var queue = new PriorityQueue<string, (int Urgency, long Sequence)>();
long sequence = 0;
queue.Enqueue("normal", (5, sequence++));
queue.Enqueue("urgent-first", (1, sequence++));
queue.Enqueue("urgent-second", (1, sequence++));

while (queue.TryDequeue(out var task, out var priority))
    Console.WriteLine($"{task}:{priority.Urgency}");
Console.WriteLine(queue.TryDequeue(out _, out _));

var top = new PriorityQueue<int, int>();
foreach (int value in new[] { 4, 1, 9, 2, 8 })
{
    if (top.Count < 2)
        top.Enqueue(value, value);
    else
        top.EnqueueDequeue(value, value);
}
Console.WriteLine(string.Join(",", top.UnorderedItems
    .Select(x => x.Element).OrderBy(x => x)));
```

Результат: `urgent-first:1`, `urgent-second:1`, `normal:5`, `False`, `8,9`. Во второй части хранятся два наибольших значения: после заполнения каждый новый кандидат сравнивается с минимумом. Финальная сортировка нужна только для вывода.

## Обновление приоритетов и отмена

API .NET 8 не предоставляет индексированную операцию decrease-key для уже находящегося элемента. Для планировщика можно хранить версии задач и добавлять новую запись; при извлечении устаревшая версия пропускается. Это прикладной протокол, который требует ограничения накопленных устаревших записей.

Изменяемый объект в роли priority опасен: изменение его полей не запускает перестроение кучи. Надёжнее передавать стабильное значение приоритета и явно выполнять обновление. Порядок элементов из `UnorderedItems` не используют для выбора следующего задания.

## Подводные камни

- Ожидать FIFO при равном приоритете без tie-breaker.
- Забывать, что по умолчанию первым идёт минимум.
- Использовать in-memory очередь как устойчивое хранилище заданий.
- Делить одну обычную PriorityQueue между потоками без синхронизации.

## См. также

- [Куча: модель, heapify и top-k](../../../fundamentals/data-structures/07-heaps.md).
- [Графы и кратчайшие пути](../../../fundamentals/data-structures/08-graphs.md).
- [Comparers](05-equality-comparers.md).

---

← [SortedDictionary, SortedList и SortedSet](06-sorted-collections.md) · [Оглавление раздела](README.md) · [Read-only, immutable и frozen-коллекции](08-readonly-immutable-frozen.md) →

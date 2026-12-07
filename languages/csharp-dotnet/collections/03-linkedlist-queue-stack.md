[Главная](../../../README.md) → [C# и .NET](../README.md) → [Коллекции](README.md) → `LinkedList<T>`, `Queue<T>` и `Stack<T>`

# `LinkedList<T>`, `Queue<T>` и `Stack<T>`

> LinkedList работает с узлами, Queue поддерживает FIFO, Stack — LIFO; эти задачи не требуют одной и той же структуры.

## Содержание

- [LinkedList: значение и узел](#linkedlist-значение-и-узел)
- [Queue и Stack](#queue-и-stack)
- [Пример порядка и переноса узла](#пример-порядка-и-переноса-узла)
- [Как выбирать](#как-выбирать)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## LinkedList: значение и узел

`LinkedList<T>` — двусвязный список. `Find(value)` ищет узел за O(n), а вставка рядом с известным узлом и удаление самого узла выполняются за O(1). Индексатора нет. У `LinkedListNode<T>` есть связи, значение и принадлежность списку; один узел нельзя одновременно добавить в два списка. Источник: [Microsoft: LinkedList](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.linkedlist-1?view=net-8.0).

Для переноса узел сначала удаляют, потом вставляют заново. Это полезно, например, если отдельный индекс уже хранит ссылки на узлы. Без такого индекса поиск может перекрыть выигрыш от дешёвой перестановки.

## Queue и Stack

`Queue<T>` использует кольцевой массив: голова и хвост двигаются без сдвига всех элементов. `Enqueue` амортизированно O(1), отдельное расширение O(n), `Dequeue` и `Peek` O(1). Источник: [Microsoft: Queue](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.queue-1?view=net-8.0).

`Stack<T>` работает с концом массивного буфера. `Push` амортизированно O(1), `Pop` и `Peek` O(1). При расширении `Push` может стоить O(n). `TryPop` и `TryDequeue` возвращают `false` для пустой коллекции; обычные методы извлечения бросают исключение. Источник: [Microsoft: Stack](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.stack-1?view=net-8.0).

## Пример порядка и переноса узла

```csharp
var linked = new LinkedList<string>();
linked.AddLast("A");
var node = linked.AddLast("B");
linked.AddLast("C");
linked.Remove(node);
linked.AddFirst(node);
Console.WriteLine(string.Join(",", linked));

var queue = new Queue<string>();
queue.Enqueue("A");
queue.Enqueue("B");
while (queue.TryDequeue(out var item))
    Console.WriteLine($"queue:{item}");
Console.WriteLine(queue.TryDequeue(out _));

var stack = new Stack<string>();
stack.Push("A");
stack.Push("B");
while (stack.TryPop(out var item))
    Console.WriteLine($"stack:{item}");
```

Результат: `B,A,C`; очередь выводит `queue:A`, `queue:B`, затем `False`; стек — `stack:B`, `stack:A`.

## Как выбирать

| Нужно | Начальный выбор |
|---|---|
| Доступ по индексу и проход | Массив или List |
| Быстро двигать уже известные узлы | LinkedList |
| Обрабатывать в порядке поступления | Queue |
| Извлекать последнее добавленное | Stack |
| Асинхронно ждать данные и ограничивать поток | Channel, см. раздел синхронизации |

`capacity` конструктора Queue или Stack — начальный резерв, а не максимальный размер. Для bounded producer-consumer нужна отдельная семантика ожидания или отказа. Обычные коллекции этого не дают.

## Подводные камни

- Выбирать LinkedList только из-за частых вставок, не учитывая поиск, память и GC.
- Проверять Count, а затем извлекать в конкурентном коде как будто это атомарно.
- Путать порядок выдачи FIFO с порядком окончания работы.
- Применять обычные Queue и Stack как потокобезопасные контейнеры.

## См. также

- [Связные списки](../../../fundamentals/data-structures/03-linked-lists.md).
- [Стек, очередь и deque](../../../fundamentals/data-structures/04-stacks-queues-deques.md).
- [Concurrent-коллекции и Channel](../synchronization/07-concurrent-collections.md).

---

← [Массивы и `List<T>`: capacity и копирование](02-arrays-list.md) · [Оглавление раздела](README.md) · [`Dictionary<TKey,TValue>` и `HashSet<T>`](04-dictionary-hashset.md) →

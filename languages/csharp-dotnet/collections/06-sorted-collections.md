[Главная](../../../README.md) → [C# и .NET](../README.md) → [Коллекции](README.md) → SortedDictionary, SortedList и SortedSet

# SortedDictionary, SortedList и SortedSet

> Упорядоченные коллекции похожи по API, но отличаются размещением данных, стоимостью изменений и правилами уникальности.

## Содержание

- [Дерево или отсортированные массивы](#дерево-или-отсортированные-массивы)
- [SortedList не является List отсортированных объектов](#sortedlist-не-является-list-отсортированных-объектов)
- [Пример порядка и дубликатов](#пример-порядка-и-дубликатов)
- [Диапазоны и компаратор](#диапазоны-и-компаратор)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Дерево или отсортированные массивы

| Коллекция | Организация в .NET 8 | Поиск | Добавление и удаление | Порядок |
|---|---|---|---|---|
| SortedDictionary | Балансируемое дерево | O(log n) | O(log n) | По ключу |
| SortedList | Массивы ключей и значений | O(log n) | Худший случай O(n) | По ключу |
| SortedSet | Балансируемое дерево | O(log n) | O(log n) | По элементу |

Оценки предполагают O(1) сравнение. SortedDictionary удобен для регулярно меняющегося набора; SortedList избегает отдельного узла на каждую запись, но платит сдвигом массивов. Сравнение контрактов: [Microsoft: SortedDictionary](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.sorteddictionary-2?view=net-8.0).

В исходниках .NET 8 SortedSet реализует красно-чёрное дерево, а SortedList держит отдельные массивы keys и values и использует двоичный поиск. Это детали реализации в зафиксированной версии: [SortedSet.cs](https://github.com/dotnet/runtime/blob/v8.0.0/src/libraries/System.Collections/src/System/Collections/Generic/SortedSet.cs), [SortedList.cs](https://github.com/dotnet/runtime/blob/v8.0.0/src/libraries/System.Collections/src/System/Collections/Generic/SortedList.cs).

## SortedList не является List отсортированных объектов

`SortedList<TKey,TValue>` — словарь уникальных ключей. `Keys[index]` позволяет получить ключ по позиции за O(1), но индексатор самой коллекции принимает ключ. Если ключ — `int`, выражение `sorted[0]` означает ключ 0, а не первый элемент.

У SortedDictionary обычного позиционного индексатора нет. Вызов LINQ `ElementAt(i)` может потребовать линейный проход: наличие сортировки не делает коллекцию массивом.

## Пример порядка и дубликатов

```csharp
var sorted = new SortedDictionary<int, string>
{
    [30] = "C",
    [10] = "A",
    [20] = "B"
};
Console.WriteLine(string.Join(",", sorted.Keys));

var compact = new SortedList<int, string>(sorted);
Console.WriteLine(compact.Keys[0]);
Console.WriteLine(compact[20]);

var ignoreCase = new SortedSet<string>(StringComparer.OrdinalIgnoreCase)
{
    "beta", "ALPHA", "alpha"
};
Console.WriteLine(ignoreCase.Count);

var numbers = new SortedSet<int> { 1, 3, 5, 7 };
var view = numbers.GetViewBetween(3, 7);
view.Remove(5);
Console.WriteLine(string.Join(",", numbers));
```

Результат: `10,20,30`, `10`, `B`, `2`, `1,3,7`. Последний фрагмент показывает живое представление диапазона: изменение view меняет исходное множество.

## Диапазоны и компаратор

SortedSet предоставляет `GetViewBetween`: границы включительные и сравниваются установленным comparer. Вставка вне диапазона через view недопустима. Наличие такого API не означает, что все операции view, например пересчёт размера после изменений, бесплатны.

SortedDictionary не предоставляет тот же API диапазона. `Where` поверх словаря обычно фильтрует перечисление, поэтому нельзя автоматически обещать O(log n + k) на диапазон из `k` записей.

Уникальность ключа или элемента задаётся нулём comparer. Объекты с одинаковой ценой могут сливаться в SortedSet, если сравниваются только по цене; дополнительный ID решает это только при соответствующем бизнес-контракте.

## Подводные камни

- Путать `SortedList<int, T>[key]` и `List<T>[index]`.
- Менять поле сортировки объекта после вставки.
- Обещать выигрыш SortedList для любых обновлений только из-за компактности.
- Считать view независимым снимком.

## См. также

- [Деревья и балансировка](../../../fundamentals/data-structures/06-search-trees.md).
- [Equality и comparers](05-equality-comparers.md).
- [PriorityQueue](07-priority-queue.md).

---

← [Equality, hashing и comparers](05-equality-comparers.md) · [Оглавление раздела](README.md) · [`PriorityQueue<TElement,TPriority>`](07-priority-queue.md) →

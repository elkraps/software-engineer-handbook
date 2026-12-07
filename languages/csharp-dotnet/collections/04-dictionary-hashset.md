[Главная](../../../README.md) → [C# и .NET](../README.md) → [Коллекции](README.md) → `Dictionary<TKey,TValue>` и `HashSet<T>`

# `Dictionary<TKey,TValue>` и `HashSet<T>`

> Dictionary индексирует значения по ключам, HashSet проверяет уникальность; корректность обоих зависит от выбранного равенства.

## Содержание

- [Контракт и операции](#контракт-и-операции)
- [Как устроен индекс](#как-устроен-индекс)
- [Пример: частоты и уникальность](#пример-частоты-и-уникальность)
- [Набор операций и цена построения](#набор-операций-и-цена-построения)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Контракт и операции

`Dictionary<TKey,TValue>` хранит одно значение на ключ. `Add` отказывает при дубликате, индексатор присваивания заменяет значение или добавляет запись, `TryAdd` возвращает `false` без замены. `TryGetValue` удобен для отсутствующего ключа: не нужен отдельный поиск через `ContainsKey`. Порядок перечисления не определён публичным контрактом. Источник: [Microsoft: Dictionary](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.dictionary-2?view=net-8.0).

`HashSet<T>` хранит уникальные элементы: `Add` возвращает, был ли элемент новым. `UnionWith`, `IntersectWith`, `ExceptWith` изменяют множество; для независимого результата сначала нужна копия. Равенство определяется comparer множества. Источник: [Microsoft: HashSet](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.hashset-1?view=net-8.0).

## Как устроен индекс

В runtime .NET 8 Dictionary использует массив buckets и массив entries. Запись содержит хеш, переход к следующей записи цепочки, ключ и значение. Цепочки выражены индексами; это не набор отдельных объектов LinkedList. При расширении массивов меняется привязка buckets. Детали проверены по [Dictionary.cs v8.0.0](https://github.com/dotnet/runtime/blob/v8.0.0/src/libraries/System.Private.CoreLib/src/System/Collections/Generic/Dictionary.cs).

При подходящем хешировании и ограниченной загрузке поиск и удаление ожидаемо O(1), вставка ожидаемо амортизированно O(1). Коллизии могут дать O(n), расширение также требует линейной работы. Цена хеша и сравнения ключа добавляется отдельно.

## Пример: частоты и уникальность

```csharp
var words = new[] { "API", "api", "БД" };
var counts = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
var unique = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

foreach (string word in words)
{
    counts.TryGetValue(word, out int count);
    counts[word] = count + 1;
    unique.Add(word);
}

Console.WriteLine(counts["api"]);
Console.WriteLine(counts["бд"]);
Console.WriteLine(unique.Count);
Console.WriteLine(counts.TryAdd("Api", 100));
Console.WriteLine(counts["API"]);
Console.WriteLine(unique.Add("бд"));
```

Результат: `2`, `1`, `2`, `False`, `2`, `False`. Компаратор — часть контракта: здесь коды считаются без учёта регистра, включая кириллицу. Для произвольных человеческих имён такие правила нельзя выбирать автоматически.

## Набор операций и цена построения

Если проверок много, предварительное множество может заменить повторный линейный `List.Contains`. Но для единственной проверки создание таблицы добавляет аллокации и полный проход. Оценивают число запросов, размер набора и срок жизни индекса.

В подсчёте частот пример делает чтение и запись отдельно. Это корректно для одного потока, но не атомарно при нескольких writers. Для конкурентного счётчика нужен общий протокол или подходящие операции ConcurrentDictionary; фабрика там тоже имеет ограничения.

## Подводные камни

- Строить Dictionary через `ToDictionary`, не определив обработку дублирующихся ключей.
- Менять поля ключа, участвующие в равенстве и хеше.
- Зависеть от наблюдаемого порядка Dictionary после добавлений и удалений.
- Ожидать, что `ContainsValue` использует индекс ключей.

## См. также

- [Хеш-таблицы](../../../fundamentals/data-structures/05-hash-tables.md).
- [Equality и comparers](05-equality-comparers.md).
- [ConcurrentDictionary](../synchronization/07-concurrent-collections.md).

---

← [`LinkedList<T>`, `Queue<T>` и `Stack<T>`](03-linkedlist-queue-stack.md) · [Оглавление раздела](README.md) · [Equality, hashing и comparers](05-equality-comparers.md) →

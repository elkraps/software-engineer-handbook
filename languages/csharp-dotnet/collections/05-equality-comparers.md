[Главная](../../../README.md) → [C# и .NET](../README.md) → [Коллекции](README.md) → Equality, hashing и comparers

# Equality, hashing и comparers

> Равенство определяет совпадение ключей, хеш ускоряет поиск, а порядок сравнения управляет sorted-коллекциями.

## Содержание

- [Три разных контракта](#три-разных-контракта)
- [Равенство и хеш](#равенство-и-хеш)
- [Пример составного ключа](#пример-составного-ключа)
- [Порядок и уникальность](#порядок-и-уникальность)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Три разных контракта

| Механизм | Вопрос | Потребители |
|---|---|---|
| `IEquatable<T>`, `EqualityComparer<T>.Default` | Равны ли значения по правилам типа? | List.Contains и коллекции с default equality |
| `IEqualityComparer<T>` | Равны ли значения по правилам конкретной коллекции и каков хеш? | Dictionary, HashSet, часть LINQ-операций |
| `IComparer<T>` | Что раньше: x или y? | Sort, SortedSet, SortedDictionary, PriorityQueue |

Оператор `==` — отдельный механизм: его перегрузка не заставляет HashSet использовать его. Records получают сгенерированную семантику равенства, но изменяемые поля и свойства всё ещё требуют внимания.

## Равенство и хеш

`IEqualityComparer<T>` объединяет `Equals` и `GetHashCode`. Для равных значений хеш одинаков; разные значения могут иметь одинаковый хеш. Если сравнение игнорирует регистр части ключа, хеширование должно делать то же самое. Контракт: [Microsoft: IEqualityComparer](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.iequalitycomparer-1?view=net-8.0).

`HashCode.Combine` помогает совместить хеши компонентов, но не выбирает за разработчика, какие поля определяют идентичность. Значение хеша не используют как постоянный идентификатор между запусками и не подменяют им криптографическую проверку целостности.

## Пример составного ключа

Здесь SKU сравнивается ordinal без учёта регистра, а номер склада — точно. Тип ключа неизменяемый, строковое правило применяется и к equality, и к hash.

```csharp
var comparer = new StockKeyComparer();
var keys = new HashSet<StockKey>(comparer)
{
    new("sku-a", 1),
    new("SKU-A", 1),
    new("SKU-A", 2)
};
Console.WriteLine(keys.Count);
Console.WriteLine(keys.Contains(new StockKey("Sku-A", 1)));

var descending = Comparer<int>.Create((x, y) => y.CompareTo(x));
var numbers = new SortedSet<int>(descending) { int.MinValue, 0, int.MaxValue };
Console.WriteLine(numbers.Min);

public readonly record struct StockKey(string Sku, int WarehouseId);

public sealed class StockKeyComparer : IEqualityComparer<StockKey>
{
    public bool Equals(StockKey x, StockKey y) =>
        x.WarehouseId == y.WarehouseId &&
        StringComparer.OrdinalIgnoreCase.Equals(x.Sku, y.Sku);

    public int GetHashCode(StockKey key) => HashCode.Combine(
        key.Sku is null ? 0 : StringComparer.OrdinalIgnoreCase.GetHashCode(key.Sku),
        key.WarehouseId);
}
```

Результат: `2`, `True`, `2147483647`. В последней строке `Min` — первый по пользовательскому порядку, поэтому при обратном comparer это численно наибольшее значение. Проверка null в hash учитывает, что даже у record struct со строковым полем возможно значение `default`.

## Порядок и уникальность

`IComparer<T>.Compare` возвращает отрицательное число, ноль или положительное число, а не обязательно −1, 0 и 1. Результаты должны задавать согласованный транзитивный порядок. Для чисел используют `CompareTo`, а не `x - y`, которое может переполниться. Источник: [Microsoft: IComparer](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.icomparer-1?view=net-8.0).

В SortedSet результат `Compare(x, y) == 0` определяет дубликат, даже если `Equals` считает объекты разными. Если порядок по цене не должен склеивать товары, добавляют сравнение по ID при равной цене. Для технических строковых ключей явно выбирают ordinal-семантику; культурное сравнение применяют, когда этого требует предметная область.

## Подводные камни

- Переопределять Equals без согласованного GetHashCode.
- Менять ключ после вставки или использовать нестабильный comparer с меняющейся конфигурацией.
- Предполагать, что один comparer подходит для equality и ordering: интерфейсы разные.
- Считать record с изменяемыми вложенными объектами автоматически глубоко неизменяемым.

## См. также

- [Равенство в хеш-таблице](../../../fundamentals/data-structures/05-hash-tables.md).
- [Sorted-коллекции](06-sorted-collections.md).
- [Value и reference types](../clr/02-value-reference-types.md).

---

← [`Dictionary<TKey,TValue>` и `HashSet<T>`](04-dictionary-hashset.md) · [Оглавление раздела](README.md) · [SortedDictionary, SortedList и SortedSet](06-sorted-collections.md) →

[Главная](../../../README.md) → [C# и .NET](../README.md) → [Коллекции](README.md) → Read-only, immutable и frozen-коллекции

# Read-only, immutable и frozen-коллекции

> Read-only ограничивает доступ, immutable сохраняет версии, frozen оптимизирует готовый набор для чтения; это разные гарантии.

## Содержание

- [Представление, снимок и неизменяемость](#представление-снимок-и-неизменяемость)
- [Immutable и structural sharing](#immutable-и-structural-sharing)
- [Frozen для готовых справочников](#frozen-для-готовых-справочников)
- [Пример разных гарантий](#пример-разных-гарантий)
- [Публикация между потоками](#публикация-между-потоками)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Представление, снимок и неизменяемость

| Вариант | Изменяется через него | Видит изменения источника | Основное назначение |
|---|---|---|---|
| IReadOnlyList над List | Через этот интерфейс нет | Да | Ограничить контракт |
| List.AsReadOnly | Нет | Да | Запретить мутацию через обёртку |
| ToArray | Элементы массива менять можно | Структурные изменения не видит | Получить поверхностный снимок |
| ImmutableList | Возвращает новую версию | Нет | Сохранять независимые версии |
| FrozenDictionary / FrozenSet | Не изменяется | Нет | Много чтений после построения |

Обёртка `ReadOnlyCollection<T>` не копирует источник и отражает его изменения. Ни обёртка, ни поверхностная копия не делают объекты-элементы неизменяемыми. Источник: [Microsoft: ReadOnlyCollection](https://learn.microsoft.com/en-us/dotnet/api/system.collections.objectmodel.readonlycollection-1?view=net-8.0).

## Immutable и structural sharing

`ImmutableList<T>.Add` возвращает версию с добавленным элементом; исходная остаётся прежней. Новая версия может разделять неизменившиеся части структуры со старой, а не копировать весь набор. В .NET 8 ImmutableList основан на AVL-дереве: изменение копирует затронутый путь. Это деталь [ImmutableList_1.cs v8.0.0](https://github.com/dotnet/runtime/blob/v8.0.0/src/libraries/System.Collections.Immutable/src/System/Collections/Immutable/ImmutableList_1.cs).

Из этого не следует, что все immutable-типы имеют одинаковую сложность. `ImmutableArray<T>` использует массив, а добавление требует нового массива с переносом данных. Для пакетного построения поддерживаемый коллекцией builder уменьшает промежуточную работу; сам изменяемый builder не предназначен для совместного конкурентного редактирования.

## Frozen для готовых справочников

Frozen-коллекции появились в .NET 8. Они ориентированы на редкое построение и частые чтения. Построение может быть сравнительно дорогим; конкретная выгода зависит от ключей, comparer и нагрузки. Нет гарантии, что frozen быстрее обычного словаря в любом размере и сценарии. Источник: [Microsoft: FrozenDictionary](https://learn.microsoft.com/en-us/dotnet/api/system.collections.frozen.frozendictionary-2?view=net-8.0).

Типичный проектный выбор: собрать таблицу маршрутизации при старте, проверить дубликаты, создать frozen-версию и использовать её до следующей замены справочника. Создавать её заново на каждый lookup бессмысленно.

## Пример разных гарантий

```csharp
using System.Collections.Frozen;
using System.Collections.Immutable;

var source = new List<int> { 1, 2 };
var view = source.AsReadOnly();
int[] snapshot = source.ToArray();
var first = source.ToImmutableList();
var second = first.Add(3);
source.Add(9);

Console.WriteLine(string.Join(",", view));
Console.WriteLine(string.Join(",", snapshot));
Console.WriteLine(string.Join(",", first));
Console.WriteLine(string.Join(",", second));

var mutable = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase)
{
    ["GET"] = 1
};
var frozen = mutable.ToFrozenDictionary(StringComparer.OrdinalIgnoreCase);
mutable["GET"] = 2;
Console.WriteLine(frozen["get"]);

var boxes = ImmutableList.Create(new Box { Value = 10 });
boxes[0].Value = 20;
Console.WriteLine(boxes[0].Value);

public sealed class Box
{
    public int Value { get; set; }
}
```

Результат: `1,2,9`, `1,2`, `1,2`, `1,2,3`, `1`, `20`. Неизменяемость контейнера не запрещает изменить `Box`. Comparer frozen-словаря указан явно, чтобы сохранить нужную семантику ключей.

## Публикация между потоками

Готовую неизменяемую структуру можно читать совместно, но обновление ссылки на текущую версию — отдельная задача. Два writers могут построить версии из одного исходного состояния и потерять одно изменение при обычном присваивании. Для согласования используют lock или подходящий `ImmutableInterlocked`-протокол. Побочные эффекты внутри повторяемого преобразования требуют отдельного решения.

Также нужна безопасная публикация новой ссылки и согласованность вложенных значений. Подробности остаются в [разделе синхронизации](../synchronization/07-concurrent-collections.md).

## Подводные камни

- Игнорировать результат immutable-операции и ожидать изменения исходного объекта.
- Выдавать AsReadOnly за снимок.
- Копировать контейнер и считать скопированными вложенные объекты.
- Обещать потокобезопасность всего бизнес-процесса из-за immutable-контейнера.

## См. также

- [Интерфейсы и перечисление](01-interfaces-enumeration.md).
- [Массивы и копирование](02-arrays-list.md).
- [Concurrent и immutable в многопоточности](../synchronization/07-concurrent-collections.md).

---

← [`PriorityQueue<TElement,TPriority>`](07-priority-queue.md) · [Оглавление раздела](README.md)

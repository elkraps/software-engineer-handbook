[Главная](../../../README.md) → [C# и .NET](../README.md) → [Буферы и владение памятью в .NET](README.md) → `Memory<T>` и владение буфером

# `Memory<T>` и владение буфером

> Memory можно передать через await, но доступ к ней допустим только пока действует владение или аренда соответствующего буфера.

## Содержание

- [Owner, consumer и lease](#owner-consumer-и-lease)
- [Пример с явным владельцем](#пример-с-явным-владельцем)
- [Передача владения](#передача-владения)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Owner, consumer и lease

`Memory<T>` и `ReadOnlyMemory<T>` — представления, которые допускают хранение в обычных объектах и передачу async-методам. Они не освобождают память автоматически. `IMemoryOwner<T>` обозначает владельца ресурса с явным Dispose; полученное представление после этого не считается действительным.

Различают owner, consumer и lease — период разрешённого использования. Async consumer заканчивает lease при завершении возвращённой Task, если контрактом не передано владение. Основание: [Memory usage guidelines](https://learn.microsoft.com/en-us/dotnet/standard/memory-and-spans/memory-t-usage-guidelines).

## Пример с явным владельцем

Самостоятельная консольная программа .NET 8:

```csharp
using System.Buffers;

using IMemoryOwner<byte> owner = MemoryPool<byte>.Shared.Rent(16);
Memory<byte> message = owner.Memory[..3];
message.Span[0] = 7;
message.Span[1] = 8;
message.Span[2] = 9;
int first = await ReadFirstAsync(message);
Console.WriteLine(first);
Console.WriteLine(message.Length);

static async Task<int> ReadFirstAsync(ReadOnlyMemory<byte> input)
{
    await Task.Yield();
    return input.Span[0];
}
```

Вывод: `7`, `3`. Owner живёт до завершения await. Запрос Rent задаёт минимальную вместимость, поэтому передаётся ограниченный slice с логической длиной.

## Передача владения

Если метод принимает только `ReadOnlyMemory<byte>`, это не объясняет, кому возвращать буфер в пул. Контракт должен явно обозначать завершение использования. При передаче owner получатель становится ответственным за Dispose; отправитель больше не обращается к view без отдельного соглашения.

Очередь фоновой работы усложняет ситуацию: возвращение метода enqueue может означать лишь принятие в очередь, а не конец чтения данных. Требуются либо копия, либо передача owner до фактического завершения обработки.

## Подводные камни

- Освобождать owner сразу после запуска Task без ожидания.
- Считать ReadOnlyMemory гарантией неизменности исходного массива.
- Держать маленький slice и не учитывать, что он удерживает весь исходный объект.

## См. также

- [ArrayPool](04-arraypool.md).
- [Жизненный цикл consumer](../messaging/03-lifecycle.md).

---

← [`Span<T>` и slicing](01-span.md) · [Оглавление раздела](README.md) · [stackalloc и время жизни](03-stackalloc.md) →

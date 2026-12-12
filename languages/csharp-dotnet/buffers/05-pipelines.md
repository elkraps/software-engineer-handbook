[Главная](../../../README.md) → [C# и .NET](../README.md) → [Буферы и владение памятью в .NET](README.md) → System.IO.Pipelines: частичные сообщения

# System.IO.Pipelines: частичные сообщения

> Pipelines отделяет получение байтов от разбора сообщений; reader обязан точно сообщать, какие данные обработаны и просмотрены.

## Содержание

- [Reader, writer и framing](#reader-writer-и-framing)
- [Пример строкового framing](#пример-строкового-framing)
- [Завершение и backpressure](#завершение-и-backpressure)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Reader, writer и framing

Рамка: C# 12/.NET 8, консольный проект с `FrameworkReference` на `Microsoft.AspNetCore.App` для System.IO.Pipelines. Reader получает `ReadOnlySequence<byte>`, которая может состоять из нескольких сегментов. Нельзя предполагать один непрерывный массив или одно сообщение на ReadAsync.

`AdvanceTo(consumed, examined)` освобождает обработанный префикс и сообщает границу исследования. Неверные позиции могут вызвать повторное чтение без ожидания, удержание памяти или зависание. После AdvanceTo прежние views нельзя сохранять для дальнейшего чтения. Источник: [Microsoft Pipelines](https://learn.microsoft.com/en-us/dotnet/standard/io/pipelines).

## Пример строкового framing

Самостоятельная программа; сообщение заканчивается LF, максимум 16 байтов без LF. Неполное сообщение при EOF считается ошибкой.

```csharp
using System.Buffers;
using System.IO.Pipelines;
using System.Text;

var pipe = new Pipe();
Task reading = ReadLinesAsync(pipe.Reader);
await pipe.Writer.WriteAsync(Encoding.UTF8.GetBytes("he"));
await pipe.Writer.WriteAsync(Encoding.UTF8.GetBytes("llo\nbye\n"));
await pipe.Writer.CompleteAsync();
await reading;

static async Task ReadLinesAsync(PipeReader reader)
{
    try
    {
        while (true)
        {
            ReadResult result = await reader.ReadAsync();
            ReadOnlySequence<byte> buffer = result.Buffer;
            try
            {
                while (TryReadLine(ref buffer, out var line))
                    Console.WriteLine(Encoding.UTF8.GetString(line.ToArray()));
                if (buffer.Length > 16 || (result.IsCompleted && !buffer.IsEmpty))
                    throw new InvalidDataException("Invalid or incomplete frame.");
            }
            finally
            {
                reader.AdvanceTo(buffer.Start, buffer.End);
            }
            if (result.IsCompleted)
                break;
        }
    }
    finally
    {
        await reader.CompleteAsync();
    }
}

static bool TryReadLine(ref ReadOnlySequence<byte> buffer,
    out ReadOnlySequence<byte> line)
{
    SequencePosition? delimiter = buffer.PositionOf((byte)'\n');
    if (delimiter is null)
    {
        line = default;
        return false;
    }
    line = buffer.Slice(0, delimiter.Value);
    if (line.Length > 16)
        throw new InvalidDataException("Frame is too large.");
    buffer = buffer.Slice(buffer.GetPosition(1, delimiter.Value));
    return true;
}
```

Вывод: `hello`, затем `bye`, независимо от границ ReadAsync. ToArray делает явную копию, поэтому пример не называется zero-allocation.

## Завершение и backpressure

Production-код дополнительно согласует отмену обеих сторон, исключения producer и consumer и поведение FlushAsync. Большой непрочитанный хвост удерживает память; лимит сообщения и пороги backpressure нужны одновременно.

## Подводные камни

- Хранить sequence после AdvanceTo.
- Считать EndOfStream успешным завершением незаконченного frame.
- Декодировать UTF-8 по произвольным фрагментам без учёта границ символов.

## См. также

- [TCP и framing](../../../backend/networking/03-transports.md).
- [Kestrel](../aspnet-core/01-kestrel.md).

---

← [`ArrayPool<T>`: аренда и возврат](04-arraypool.md) · [Оглавление раздела](README.md)

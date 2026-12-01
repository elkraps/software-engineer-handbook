[Главная](../../../README.md) → [C#/.NET](../README.md) → [EF Core + LINQ: доступ к данным в .NET](README.md) → Pessimistic и Optimistic Locking: практика C#/.NET

# Pessimistic и Optimistic Locking: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../backend/databases/03-locking.md).

[Общая теория](../../../backend/databases/03-locking.md) · [Раздел](README.md)

Примеры реализации и особенности платформы. Фрагменты иллюстрируют механизмы; используемые версии и ограничения сохранены из исходных материалов.

## Содержание

- [Optimistic Locking](#optimistic-locking)
- [Подводные камни](#подводные-камни)

## Optimistic Locking

Предполагает, что конфликты **редки** — предварительная блокировка между чтением и записью не удерживается; сам UPDATE блокирует строки. При записи проверяется, не изменилась ли строка с момента чтения.

### Паттерн с version-колонкой

```sql
-- 1. Читаем строку с версией
SELECT id, name, price, version FROM products WHERE id = 1;
-- → version = 5

-- 2. Обновляем с проверкой версии
UPDATE products
SET price = 999, version = version + 1
WHERE id = 1 AND version = 5;

-- Если конкурент успел изменить строку — version != 5
-- → UPDATE затронул 0 строк → приложение знает о конфликте и повторяет
```

### EF Core — встроенная поддержка

Ниже `byte[]` с `[Timestamp]` — пример для SQL Server provider, а не PostgreSQL. Для Npgsql приведён отдельный вариант далее. Требуются EF Core, соответствующий provider и `System.ComponentModel.DataAnnotations`.

```csharp
public class Product
{
    public int Id { get; set; }
    public string Name { get; set; } = default!;
    public decimal Price { get; set; }

    // SQL Server provider: database-generated rowversion.
    [Timestamp]
    public byte[] RowVersion { get; set; } = default!;
}
```

```csharp
// EF Core автоматически добавляет WHERE RowVersion = @original в UPDATE
// При конфликте бросает DbUpdateConcurrencyException
try
{
    await context.SaveChangesAsync();
}
catch (DbUpdateConcurrencyException ex)
{
    var entry = ex.Entries.Single();
    var dbValues = await entry.GetDatabaseValuesAsync();

    if (dbValues == null)
    {
        // Строка удалена другим пользователем
        throw new InvalidOperationException("Record was deleted by another user.");
    }

    // Conflict resolution is an application decision; do not overwrite silently.
    throw;
}
```

```mermaid
sequenceDiagram
    participant T1
    participant DB
    participant T2

    T1->>DB: SELECT id, price, version=5
    T2->>DB: SELECT id, price, version=5
    T1->>DB: UPDATE WHERE version=5 → OK (version → 6)
    T2->>DB: UPDATE WHERE version=5 → 0 rows affected!
    Note over T2: Conflict detected → reload + retry
```

---

## Подводные камни

**Долгие блокировки при pessimistic locking** — если транзакция держит `FOR UPDATE` и выполняет медленную операцию (HTTP-запрос, вычисления), все конкурирующие транзакции ждут. Никогда не делай внешних вызовов внутри транзакции с блокировкой.

**Optimistic locking + высокая конкуренция = retry storm** — если 100 транзакций одновременно читают и пытаются обновить одну запись, 99 получат конфликт. Retry экспоненциально усугубляет нагрузку. Возможны очередность операций по ключу, атомарное обновление или pessimistic locking; повторы ограничивают.

**PostgreSQL xmin (EF Core/Npgsql 8):** используют отдельное свойство `uint Version`, отображённое как row version. Не копируют SQL Server byte[] в модель Npgsql:

```csharp
// Product.Version is declared as uint.
modelBuilder.Entity<Product>()
    .Property(product => product.Version)
    .IsRowVersion();
// Npgsql maps this property to xmin.
```

**Advisory Locks** — PostgreSQL предоставляет блокировки на уровне приложения (не строк):

```sql
-- Взять application-level lock (id = произвольное int8)
SELECT pg_advisory_lock(12345);
-- ... критическая секция ...
SELECT pg_advisory_unlock(12345);

-- Транзакционный advisory lock (снимается автоматически при COMMIT)
SELECT pg_advisory_xact_lock(12345);
```

Полезно для распределённых мьютексов без строки в таблице.

---

---

← [Уровни изоляции транзакций: практика C#/.NET](09-transaction-isolation.md) · [Оглавление раздела](README.md) · [JOIN: типы и алгоритмы PostgreSQL: практика C#/.NET](11-join-algorithms.md) →

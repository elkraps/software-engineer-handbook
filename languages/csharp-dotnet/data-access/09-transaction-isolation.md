[Главная](../../../README.md) → [C#/.NET](../README.md) → [EF Core + LINQ: доступ к данным в .NET](README.md) → Уровни изоляции транзакций: практика C#/.NET

# Уровни изоляции транзакций: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../backend/databases/01-transaction-isolation.md).

[Общая теория](../../../backend/databases/01-transaction-isolation.md) · [Раздел](README.md)

Примеры реализации и особенности платформы. Фрагменты иллюстрируют механизмы; используемые версии и ограничения сохранены из исходных материалов.

## Содержание

- [Явная транзакция EF Core](#явная-транзакция-ef-core)
- [Подводные камни](#подводные-камни)

## Явная транзакция EF Core

Контекст: EF Core 8, Npgsql EF provider 8 и PostgreSQL 16. Уровень выбирают при начале транзакции. Один SaveChanges обычно атомарен сам по себе; если правило включает предшествующие чтения и несколько сохранений, их объединяют явной границей.

```csharp
await using var transaction = await context.Database.BeginTransactionAsync(
    System.Data.IsolationLevel.Serializable, cancellationToken);

// Read the required state and validate the invariant here.
// Apply changes to tracked entities in this same context.
await context.SaveChangesAsync(cancellationToken);
await transaction.CommitAsync(cancellationToken);
```

Это фрагмент границы, без предметной модели и политики повторов. При serialization failure повторяют всю единицу работы с новым чтением, а не только SaveChanges. Внешние вызовы rollback не отменяет. При включённой execution strategy пользовательскую транзакцию выполняют через согласованный с ней delegate; ручная транзакция не становится автоматически повторяемой.

## Подводные камни

SET TRANSACTION после первого запроса запрещён PostgreSQL; вне явной транзакции такая команда не задаёт уровень будущему набору операций. Serializable может завершиться конфликтом. Стабильный Repeatable Read snapshot не защищает любое правило между несколькими строками: выбирают защиту конкретного инварианта.

---

← [Dapper: micro-ORM и комбинирование с EF Core](08-dapper.md) · [Оглавление раздела](README.md) · [Pessimistic и Optimistic Locking: практика C#/.NET](10-locking.md) →

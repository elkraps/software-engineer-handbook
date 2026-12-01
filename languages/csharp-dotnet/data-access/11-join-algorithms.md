[Главная](../../../README.md) → [C#/.NET](../README.md) → [EF Core + LINQ: доступ к данным в .NET](README.md) → JOIN: типы и алгоритмы PostgreSQL: практика C#/.NET

# JOIN: типы и алгоритмы PostgreSQL: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../backend/databases/05-join-algorithms.md).

[Общая теория](../../../backend/databases/05-join-algorithms.md) · [Раздел](README.md)

Примеры реализации и особенности платформы. Фрагменты иллюстрируют механизмы; используемые версии и ограничения сохранены из исходных материалов.

## Содержание

- [Контекст и проверка](#контекст-и-проверка)
- [N+1 проблема](#n1-проблема)

## Контекст и проверка

Примеры рассчитаны на EF Core 8 с Npgsql 8/PostgreSQL 16; модель Users/Orders и конфигурация контекста опущены. Считают число выполненных команд, объём результата и время на репрезентативных данных. ToQueryString помогает посмотреть форму запроса; SQL-логирование не требует включать sensitive parameter values.

Include нужен, когда требуются сами заказы. Для счётчика достаточно проекции; получение всех сущностей ради Count увеличивает объём. Фактический JOIN-алгоритм выбирает PostgreSQL, а не имя LINQ-метода.

## N+1 проблема

Классический антипаттерн в ORM: 1 запрос для списка + N запросов для каждого элемента.

```csharp
// ❌ N+1: 1 SELECT users + N SELECT orders для каждого пользователя
var users = await context.Users.ToListAsync();
foreach (var user in users)
{
    // Выполняется отдельный запрос для каждого user!
    var orders = await context.Orders
        .Where(o => o.UserId == user.Id)
        .ToListAsync();
    Console.WriteLine($"{user.Name}: {orders.Count} orders");
}
// 100 пользователей = 101 запрос в БД
```

```csharp
// Load the related orders; SQL shape depends on query splitting configuration.
var users = await context.Users
    .Include(u => u.Orders)
    .ToListAsync();
// Single-query mode typically uses a JOIN; split-query mode issues a bounded set.
```

```csharp
// Project only the values needed by the response.
var result = await context.Users
    .Select(u => new
    {
        u.Name,
        OrderCount = u.Orders.Count()
    })
    .ToListAsync();
// The provider may use a correlated aggregate; inspect the generated SQL.
```

**Как обнаружить N+1:** включить логирование SQL-запросов:

```csharp
// В Program.cs
builder.Services.AddDbContext<AppDbContext>(options =>
    options.UseNpgsql(connectionString)
           .LogTo(Console.WriteLine, LogLevel.Information));
```

Или использовать MiniProfiler / EF Core interceptors.

---

---

← [Pessimistic и Optimistic Locking: практика C#/.NET](10-locking.md) · [Оглавление раздела](README.md)

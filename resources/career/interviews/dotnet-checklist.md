[Главная](../../../README.md) → [Полезные ресурсы](../../README.md) → [Карьера](../README.md) → [Подготовка к собеседованиям](README.md) → .NET Backend Interview Checklist

# .NET Backend Interview Checklist

Чеклист вопросов для собеседований на позицию .NET Backend Developer (middle/senior).

---

## 1. ООП и основы C#

### Концепции ООП
- [ ] Что такое ООП? Назови четыре принципа (инкапсуляция, наследование, полиморфизм, абстракция) — объясни каждый с примером на C# — [fundamentals/programming-principles/01-oop-principles.md](../../../fundamentals/programming-principles/01-oop-principles.md)
- [ ] Чем абстрактный класс отличается от интерфейса? Когда использовать каждый? — [fundamentals/programming-principles/01-oop-principles.md](../../../fundamentals/programming-principles/01-oop-principles.md)
- [ ] Что такое полиморфизм? Чем compile-time (перегрузка) отличается от runtime (переопределение)? Как работает vtable? — [fundamentals/programming-principles/01-oop-principles.md](../../../fundamentals/programming-principles/01-oop-principles.md)
- [ ] Что такое ковариантность и контравариантность в generic-типах и делегатах?
- [ ] Чем `sealed` класс отличается от обычного? Когда это важно для производительности? — [fundamentals/programming-principles/01-oop-principles.md](../../../fundamentals/programming-principles/01-oop-principles.md)
- [ ] Что такое Fragile Base Class Problem? Почему `override` и `new` — не одно и то же? — [fundamentals/programming-principles/01-oop-principles.md](../../../fundamentals/programming-principles/01-oop-principles.md)
- [ ] Иерархия интерфейсов коллекций (`IEnumerable`/`ICollection`/`IList`), concurrent-коллекции — [fundamentals/programming-principles/07-collections.md](../../../languages/csharp-dotnet/design/07-collections.md)

### Типы данных C#
- [ ] Чем value type отличается от reference type? Где хранится каждый? — [languages/csharp-dotnet/clr/02-value-reference-types.md](../../../languages/csharp-dotnet/clr/02-value-reference-types.md)
- [ ] Что такое boxing/unboxing? Почему это дорого? Как избежать? — [languages/csharp-dotnet/clr/06-boxing.md](../../../languages/csharp-dotnet/clr/06-boxing.md)
- [ ] Чем `struct` отличается от `class` и `record`? Когда использовать struct? — [languages/csharp-dotnet/clr/05-struct-class-record.md](../../../languages/csharp-dotnet/clr/05-struct-class-record.md)
- [ ] Как работает `string` в .NET? Что такое string interning? Почему string иммутабельный? — [languages/csharp-dotnet/clr/03-string.md](../../../languages/csharp-dotnet/clr/03-string.md)
- [ ] Что такое стек и куча? Что куда попадает? — [languages/csharp-dotnet/clr/04-stack-heap.md](../../../languages/csharp-dotnet/clr/04-stack-heap.md)

### Generics и делегаты
- [ ] Что такое generics? Зачем они нужны? Что такое generic constraints (`where T : class`, `new()`, etc.)?
- [ ] Чем `Func<T>`, `Action<T>` и `Predicate<T>` отличаются? Когда использовать каждый?
- [ ] Что такое expression tree? Как LINQ провайдеры используют `Expression<Func<T>>`?
- [ ] Что такое `delegate` под капотом? Как работает multicast delegate?
- [ ] Чем `event` отличается от `delegate`? Что такое event accessor?

### Паттерны C# (современные возможности)
- [ ] Что такое pattern matching в C#? Примеры `switch expression`, `is` patterns, `when` guard
- [ ] Что такое nullable reference types (`?`)? Как включить и как работает flow analysis?
- [ ] Что такое `record` и `record struct`? Как работает value equality? Что генерирует компилятор?
- [ ] Что такое `ref struct` и `Span<T>`? Зачем они нужны и где используются?
- [ ] Что такое `IDisposable`/`using`? Зачем нужен `IAsyncDisposable`? — [languages/csharp-dotnet/clr/08-finalization-dispose.md](../../../languages/csharp-dotnet/clr/08-finalization-dispose.md)

---

## 2. CLR и рантайм

### Сборщик мусора
- [ ] Как работает GC в .NET? Что такое поколения (Gen0, Gen1, Gen2, LOH)? — [languages/csharp-dotnet/clr/07-gc.md](../../../languages/csharp-dotnet/clr/07-gc.md)
- [ ] Что такое финализатор? Чем отличается от `Dispose`? Почему финализатор плохо использовать? — [languages/csharp-dotnet/clr/08-finalization-dispose.md](../../../languages/csharp-dotnet/clr/08-finalization-dispose.md)
- [ ] Что такое Large Object Heap? Почему он не компактируется по умолчанию? — [languages/csharp-dotnet/clr/07-gc.md](../../../languages/csharp-dotnet/clr/07-gc.md)
- [ ] Что такое `GC.Collect()`? Когда его допустимо вызвать? Почему обычно не нужно?
- [ ] Что такое `WeakReference<T>`? Когда он полезен?

### CLR и JIT
- [ ] Что такое CLR? Что такое JIT? Чем AOT отличается от JIT? — [languages/csharp-dotnet/clr/01-dotnet-platform.md](../../../languages/csharp-dotnet/clr/01-dotnet-platform.md)
- [ ] Что такое assembly? Что такое MSIL/IL? Как выглядит пайплайн компиляции .NET?
- [ ] Что такое reflection? Как работает `typeof()`, `GetType()`, `Activator.CreateInstance()`?
- [ ] Что такое source generators? Когда использовать вместо reflection?
- [ ] Что такое интерфейсы под капотом в CLR? Как работает dispatch? — [languages/csharp-dotnet/clr/09-interfaces.md](../../../languages/csharp-dotnet/clr/09-interfaces.md)

---

## 3. Async/Await и многопоточность

### Async/Await
- [ ] Как работает `async/await` под капотом? Что такое state machine? — [languages/csharp-dotnet/async-await/03-state-machine.md](../../../languages/csharp-dotnet/async-await/03-state-machine.md)
- [ ] Что такое `Task` vs `ValueTask`? Когда использовать `ValueTask`? — [languages/csharp-dotnet/async-await/07-valuetask.md](../../../languages/csharp-dotnet/async-await/07-valuetask.md)
- [ ] Что такое `SynchronizationContext`? Зачем `ConfigureAwait(false)`? — [languages/csharp-dotnet/async-await/06-synchronization-context.md](../../../languages/csharp-dotnet/async-await/06-synchronization-context.md)
- [ ] Что такое `CancellationToken`? Как правильно пробрасывать через цепочку вызовов? — [languages/csharp-dotnet/async-await/08-cancellation.md](../../../languages/csharp-dotnet/async-await/08-cancellation.md)
- [ ] Антипаттерны async: `.Result`, `.Wait()`, `async void`, fire-and-forget — [languages/csharp-dotnet/async-await/10-antipatterns.md](../../../languages/csharp-dotnet/async-await/10-antipatterns.md)
- [ ] Что такое ThreadPool? Как он управляет потоками? — [languages/csharp-dotnet/async-await/01-threadpool.md](../../../languages/csharp-dotnet/async-await/01-threadpool.md)
- [ ] Что такое awaitable паттерн? Можно ли сделать `await` над чем-то кастомным? — [languages/csharp-dotnet/async-await/04-awaitable-pattern.md](../../../languages/csharp-dotnet/async-await/04-awaitable-pattern.md)

### Примитивы синхронизации
- [ ] Что такое `lock`/`Monitor`? Как работает под капотом? Что такое deadlock? — [languages/csharp-dotnet/synchronization/02-lock-monitor.md](../../../languages/csharp-dotnet/synchronization/02-lock-monitor.md)
- [ ] Чем `SemaphoreSlim` отличается от `Semaphore`? Когда использовать каждый? — [languages/csharp-dotnet/synchronization/03-rw-sem-event.md](../../../languages/csharp-dotnet/synchronization/03-rw-sem-event.md)
- [ ] Что такое `ReaderWriterLockSlim`? Когда выгоден? — [languages/csharp-dotnet/synchronization/03-rw-sem-event.md](../../../languages/csharp-dotnet/synchronization/03-rw-sem-event.md)
- [ ] Что такое `Interlocked`? Что такое `volatile`? Как работает memory model? — [languages/csharp-dotnet/synchronization/05-interlocked-volatile.md](../../../languages/csharp-dotnet/synchronization/05-interlocked-volatile.md)
- [ ] Что такое `ConcurrentDictionary`, `ConcurrentQueue`, `Channel<T>`? — [languages/csharp-dotnet/synchronization/07-concurrent-collections.md](../../../languages/csharp-dotnet/synchronization/07-concurrent-collections.md)
- [ ] Классические проблемы: deadlock, livelock, race condition, starvation — [languages/csharp-dotnet/synchronization/08-problems.md](../../../languages/csharp-dotnet/synchronization/08-problems.md)

### TPL и параллелизм
- [ ] Чем конкурентность отличается от параллелизма? — [languages/csharp-dotnet/parallelism/01-concurrency-vs-parallelism.md](../../../languages/csharp-dotnet/parallelism/01-concurrency-vs-parallelism.md)
- [ ] `Task.Run` vs `Task.Factory.StartNew` — в чём разница? — [languages/csharp-dotnet/parallelism/02-task-run.md](../../../languages/csharp-dotnet/parallelism/02-task-run.md)
- [ ] Что такое `Parallel.For`/`Parallel.ForEach`? Когда ускорит, а когда замедлит? — [languages/csharp-dotnet/parallelism/03-parallel.md](../../../languages/csharp-dotnet/parallelism/03-parallel.md)
- [ ] Что такое PLINQ? Когда использовать `.AsParallel()`? — [languages/csharp-dotnet/parallelism/04-plinq.md](../../../languages/csharp-dotnet/parallelism/04-plinq.md)
- [ ] Что такое TPL Dataflow? Когда использовать вместо `Channel<T>`? — [languages/csharp-dotnet/parallelism/05-dataflow.md](../../../languages/csharp-dotnet/parallelism/05-dataflow.md)

---

## 4. ASP.NET Core Pipeline

### Архитектура и Kestrel
- [ ] Что такое Kestrel? Зачем нужен reverse proxy (Nginx/IIS) перед ним? — [languages/csharp-dotnet/aspnet-core/01-kestrel.md](../../../languages/csharp-dotnet/aspnet-core/01-kestrel.md)
- [ ] Как выглядит жизненный цикл HTTP-запроса в ASP.NET Core? — [languages/csharp-dotnet/aspnet-core/02-request-lifecycle.md](../../../languages/csharp-dotnet/aspnet-core/02-request-lifecycle.md)

### Middleware
- [ ] Что такое middleware? Как работает конвейер? Чем `Use()`, `Run()`, `Map()` отличаются? — [languages/csharp-dotnet/aspnet-core/03-middleware.md](../../../languages/csharp-dotnet/aspnet-core/03-middleware.md)
- [ ] Каков правильный порядок middleware в `Program.cs`? Почему порядок важен? — [languages/csharp-dotnet/aspnet-core/03-middleware.md](../../../languages/csharp-dotnet/aspnet-core/03-middleware.md)
- [ ] Как написать кастомный middleware? Какой lifecycle у сервисов в middleware? — [languages/csharp-dotnet/aspnet-core/03-middleware.md](../../../languages/csharp-dotnet/aspnet-core/03-middleware.md)

### Dependency Injection
- [ ] Что такое DI в ASP.NET Core? Чем `Singleton`, `Scoped`, `Transient` отличаются? — [languages/csharp-dotnet/aspnet-core/07-dependency-injection.md](../../../languages/csharp-dotnet/aspnet-core/07-dependency-injection.md)
- [ ] Что такое captive dependency? Почему Scoped нельзя инжектить в Singleton? — [languages/csharp-dotnet/aspnet-core/07-dependency-injection.md](../../../languages/csharp-dotnet/aspnet-core/07-dependency-injection.md)
- [ ] Что такое Keyed Services (.NET 8+)? Для чего они нужны?
- [ ] Как сделать Service Locator через `IServiceProvider`? Почему это антипаттерн?

### Routing и Model Binding
- [ ] Как работает routing в ASP.NET Core? Route templates, constraints, attribute routing — [languages/csharp-dotnet/aspnet-core/04-routing.md](../../../languages/csharp-dotnet/aspnet-core/04-routing.md)
- [ ] Что такое model binding? Откуда берёт данные (query, body, route, header)? — [languages/csharp-dotnet/aspnet-core/05-model-binding.md](../../../languages/csharp-dotnet/aspnet-core/05-model-binding.md)
- [ ] Что такое фильтры (filters)? Чем отличаются от middleware? Порядок выполнения? — [languages/csharp-dotnet/aspnet-core/10-filters.md](../../../languages/csharp-dotnet/aspnet-core/10-filters.md)

### Конфигурация и хостинг
- [ ] Как работает конфигурация в ASP.NET Core? `IOptions<T>`, `IOptionsSnapshot`, `IOptionsMonitor` — [languages/csharp-dotnet/aspnet-core/08-configuration.md](../../../languages/csharp-dotnet/aspnet-core/08-configuration.md)
- [ ] Что такое `IHostedService` и `BackgroundService`? — [languages/csharp-dotnet/aspnet-core/09-hosted-services.md](../../../languages/csharp-dotnet/aspnet-core/09-hosted-services.md)
- [ ] Как глобально обрабатывать ошибки? `UseExceptionHandler` vs exception filter vs middleware — [languages/csharp-dotnet/aspnet-core/06-exception-handling.md](../../../languages/csharp-dotnet/aspnet-core/06-exception-handling.md)

---

## 5. EF Core и LINQ

### LINQ
- [ ] Чем `IEnumerable<T>` отличается от `IQueryable<T>`? Что такое deferred execution? — [languages/csharp-dotnet/data-access/01-linq-core.md](../../../languages/csharp-dotnet/data-access/01-linq-core.md)
- [ ] Как LINQ транслируется в SQL? Что происходит при `.ToList()`, `.First()`, `.Count()`? — [languages/csharp-dotnet/data-access/01-linq-core.md](../../../languages/csharp-dotnet/data-access/01-linq-core.md)

### EF Core
- [ ] Как работает Change Tracker? Что такое `EntityState`? — [languages/csharp-dotnet/data-access/02-efcore-architecture.md](../../../languages/csharp-dotnet/data-access/02-efcore-architecture.md)
- [ ] Что такое N+1 проблема? Как обнаружить? Как исправить через `Include` или `Select`? — [languages/csharp-dotnet/data-access/05-n-plus-one.md](../../../languages/csharp-dotnet/data-access/05-n-plus-one.md)
- [ ] Чем `AsNoTracking()` полезен? Когда его применять? — [languages/csharp-dotnet/data-access/04-projection-notracking.md](../../../languages/csharp-dotnet/data-access/04-projection-notracking.md)
- [ ] Как настраивать маппинг через Fluent API? Чем лучше Data Annotations? — [languages/csharp-dotnet/data-access/07-configuration.md](../../../languages/csharp-dotnet/data-access/07-configuration.md)
- [ ] Виды связей в EF Core: one-to-one, one-to-many, many-to-many — [languages/csharp-dotnet/data-access/06-relationships.md](../../../languages/csharp-dotnet/data-access/06-relationships.md)
- [ ] Когда использовать Dapper вместо EF Core? — [languages/csharp-dotnet/data-access/08-dapper.md](../../../languages/csharp-dotnet/data-access/08-dapper.md)
- [ ] Как применять миграции в production? Code-first vs DB-first. Стратегии zero-downtime
- [ ] Что такое оптимистичный параллелизм? Как реализовать через `RowVersion`/`ConcurrencyToken`?
- [ ] `ExecuteUpdateAsync`/`ExecuteDeleteAsync` (.NET 7+) — зачем нужны? Отличие от обычного update

---

## 6. База данных

### Транзакции и изоляция
- [ ] Что такое транзакция? ACID свойства — [backend/databases/01-transaction-isolation.md](../../../backend/databases/01-transaction-isolation.md)
- [ ] Уровни изоляции: Read Uncommitted, Read Committed, Repeatable Read, Serializable — [backend/databases/01-transaction-isolation.md](../../../backend/databases/01-transaction-isolation.md)
- [ ] Аномалии: dirty read, non-repeatable read, phantom read — [backend/databases/01-transaction-isolation.md](../../../backend/databases/01-transaction-isolation.md)
- [ ] Что такое MVCC? Как PostgreSQL реализует неблокирующие чтения? — [backend/databases/02-mvcc.md](../../../backend/databases/02-mvcc.md)
- [ ] Виды блокировок в PostgreSQL: row-level, table-level, advisory locks — [backend/databases/03-locking.md](../../../backend/databases/03-locking.md)

### Индексы и оптимизация
- [ ] Что такое B-tree индекс? Как работает? Для каких запросов подходит? — [backend/databases/04-indexes.md](../../../backend/databases/04-indexes.md)
- [ ] Когда индекс не используется? Что такое index scan vs seq scan? — [backend/databases/04-indexes.md](../../../backend/databases/04-indexes.md)
- [ ] Что такое GIN/GiST индексы? Когда нужны? — [backend/databases/04-indexes.md](../../../backend/databases/04-indexes.md)
- [ ] Как читать `EXPLAIN ANALYZE`? Что такое seq scan, index scan, hash join? — [backend/databases/09-query-optimization.md](../../../backend/databases/09-query-optimization.md)
- [ ] Алгоритмы JOIN: Nested Loop, Hash Join, Merge Join — когда какой выбирает планировщик? — [backend/databases/05-join-algorithms.md](../../../backend/databases/05-join-algorithms.md)

### Масштабирование
- [ ] Что такое шардирование? Стратегии: hash sharding, range sharding. Минусы? — [backend/databases/06-sharding.md](../../../backend/databases/06-sharding.md)
- [ ] Что такое репликация? Master-Slave, синхронная vs асинхронная — [backend/databases/07-replication.md](../../../backend/databases/07-replication.md)
- [ ] Что такое HA? Failover, Patroni, connection pooling (PgBouncer) — [backend/databases/08-high-availability.md](../../../backend/databases/08-high-availability.md)

---

## 7. Web API Protocols

- [ ] Что такое REST? Принципы (stateless, uniform interface, HATEOAS). REST vs HTTP API — [backend/api-design/01-rest-design.md](../../../backend/api-design/01-rest-design.md)
- [ ] REST паттерны: versioning, pagination (offset vs cursor), partial updates (PATCH vs PUT) — [backend/api-design/02-rest-patterns.md](../../../backend/api-design/02-rest-patterns.md)
- [ ] Что такое gRPC? Protobuf vs JSON. Когда выбрать gRPC вместо REST? — [backend/api-design/03-grpc-protobuf.md](../../../backend/api-design/03-grpc-protobuf.md)
- [ ] Виды gRPC streaming: unary, server streaming, client streaming, bidirectional — [backend/api-design/04-grpc-dotnet.md](../../../languages/csharp-dotnet/api/03-grpc-dotnet.md)
- [ ] Что такое GraphQL? Resolver, N+1 в GraphQL, DataLoader — [backend/api-design/05-graphql-schema.md](../../../backend/api-design/04-graphql-schema.md)
- [ ] Сравнение REST / gRPC / GraphQL — когда что выбирать? — [backend/api-design/08-comparison.md](../../../backend/api-design/06-comparison.md)

---

## 8. SOLID и принципы проектирования

- [ ] SRP — Single Responsibility Principle: что значит «одна ответственность»? Как определить границу? — [fundamentals/programming-principles/02-solid.md](../../../fundamentals/programming-principles/02-solid.md)
- [ ] OCP — Open/Closed Principle: как расширять поведение не меняя код? Примеры через полиморфизм — [fundamentals/programming-principles/02-solid.md](../../../fundamentals/programming-principles/02-solid.md)
- [ ] LSP — Liskov Substitution Principle: что нарушает LSP? Примеры нарушений — [fundamentals/programming-principles/02-solid.md](../../../fundamentals/programming-principles/02-solid.md)
- [ ] ISP — Interface Segregation Principle: почему маленькие интерфейсы лучше fat interface? — [fundamentals/programming-principles/02-solid.md](../../../fundamentals/programming-principles/02-solid.md)
- [ ] DIP — Dependency Inversion Principle: чем отличается от DI-контейнера? — [fundamentals/programming-principles/02-solid.md](../../../fundamentals/programming-principles/02-solid.md)
- [ ] DRY, YAGNI, KISS — когда DRY вреден? Что такое wrong abstraction?
- [ ] Composition over inheritance — почему предпочтительнее? Примеры — [fundamentals/programming-principles/01-oop-principles.md](../../../fundamentals/programming-principles/01-oop-principles.md)
- [ ] GRASP: Information Expert, Creator, Controller, Low/High Cohesion, Pure Fabrication, Indirection, Protected Variations — [fundamentals/programming-principles/03-grasp.md](../../../fundamentals/programming-principles/03-grasp.md)
- [ ] God Object, Anemic Domain Model, Service Locator — почему это антипаттерны? — [fundamentals/programming-principles/08-antipatterns.md](../../../fundamentals/programming-principles/07-antipatterns.md)

---

## 9. Design Patterns

### Порождающие
- [ ] Singleton: как реализовать thread-safe в .NET? Почему Singleton в DI лучше? — [fundamentals/programming-principles/04-gof-creational.md](../../../fundamentals/programming-principles/04-gof-creational.md)
- [ ] Factory Method vs Abstract Factory — в чём разница? Примеры применения — [fundamentals/programming-principles/04-gof-creational.md](../../../fundamentals/programming-principles/04-gof-creational.md)
- [ ] Builder — когда нужен? Примеры с Fluent API — [fundamentals/programming-principles/04-gof-creational.md](../../../fundamentals/programming-principles/04-gof-creational.md)
- [ ] Prototype — когда клонирование дешевле создания? Shallow vs deep copy — [fundamentals/programming-principles/04-gof-creational.md](../../../fundamentals/programming-principles/04-gof-creational.md)

### Структурные
- [ ] Decorator — как работает? Чем отличается от Proxy? Примеры в ASP.NET (middleware) — [fundamentals/programming-principles/05-gof-structural.md](../../../fundamentals/programming-principles/05-gof-structural.md)
- [ ] Adapter vs Facade — разница, примеры — [fundamentals/programming-principles/05-gof-structural.md](../../../fundamentals/programming-principles/05-gof-structural.md)
- [ ] Composite — когда применять? Дерево объектов
- [ ] Proxy — виды (Virtual, Protection, Caching, Remote) — [fundamentals/programming-principles/05-gof-structural.md](../../../fundamentals/programming-principles/05-gof-structural.md)

### Поведенческие
- [ ] Strategy — как заменяет if/else? Пример с DI — [fundamentals/programming-principles/06-gof-behavioral.md](../../../fundamentals/programming-principles/06-gof-behavioral.md)
- [ ] Observer — EventHandler vs IObserver, Rx Extensions — [fundamentals/programming-principles/06-gof-behavioral.md](../../../fundamentals/programming-principles/06-gof-behavioral.md)
- [ ] Command — связь с CQRS. Как MediatR реализует паттерн Command — [fundamentals/programming-principles/06-gof-behavioral.md](../../../fundamentals/programming-principles/06-gof-behavioral.md)
- [ ] Chain of Responsibility — как работает? Middleware как пример в ASP.NET Core — [fundamentals/programming-principles/06-gof-behavioral.md](../../../fundamentals/programming-principles/06-gof-behavioral.md)
- [ ] Template Method — чем отличается от Strategy (наследование vs композиция)? — [fundamentals/programming-principles/06-gof-behavioral.md](../../../fundamentals/programming-principles/06-gof-behavioral.md)
- [ ] Mediator — как MediatR избавляет контроллеры от прямых зависимостей на десятки сервисов? — [fundamentals/programming-principles/06-gof-behavioral.md](../../../fundamentals/programming-principles/06-gof-behavioral.md)

---

## 10. DDD и архитектурные паттерны

### Основы DDD
- [ ] Core, Supporting и Generic Subdomains: как выделить ядро бизнеса и чем поддомен отличается от Bounded Context? — [Поддомены и конкурентное преимущество](../../../architecture/ddd/02-subdomains.md)
- [ ] Что такое DDD? Bounded Context, Ubiquitous Language — [DDD: язык, модель и границы](../../../architecture/ddd/01-modeling.md)
- [ ] Entity vs Value Object — в чём разница? Как определить? — [Entity и Value Object](../../../architecture/ddd/03-entities-values.md)
- [ ] Что такое Aggregate и Aggregate Root? Правила консистентности внутри агрегата — [Агрегаты](../../../architecture/ddd/04-aggregates.md)
- [ ] Что такое Domain Event? Как публиковать и обрабатывать? — [Доменные события](../../../architecture/ddd/08-domain-events.md)
- [ ] Что такое Repository в DDD? Чем отличается от Data Access Layer? — [Repository](../../../architecture/ddd/07-repositories.md)
- [ ] Что такое Application Service vs Domain Service? — [Прикладной и доменный сервисы](../../../architecture/ddd/06-services.md)

### CQRS и Event Sourcing
- [ ] Что такое CQRS? Зачем разделять модели чтения и записи? Когда оправдано? — [architecture/microservices/03-data-patterns.md](../../../architecture/microservices/03-data-patterns.md)
- [ ] Как реализовать CQRS с MediatR в ASP.NET Core? IRequest, IRequestHandler — [fundamentals/programming-principles/06-gof-behavioral.md](../../../fundamentals/programming-principles/06-gof-behavioral.md)
- [ ] Что такое Event Sourcing? Чем отличается от state-based хранения? — [architecture/microservices/03-data-patterns.md](../../../architecture/microservices/03-data-patterns.md)
- [ ] Что такое Outbox Pattern? Зачем нужен при работе с доменными событиями и внешними системами? — [architecture/microservices/05-saga-outbox.md](../../../architecture/microservices/05-saga-outbox.md)

### Clean Architecture
- [ ] Слои Clean Architecture / Onion Architecture: Domain, Application, Infrastructure, Presentation — [Слои приложения](../../../architecture/application-design/01-responsibilities.md), [Clean и Onion](../../../architecture/application-design/02-clean-onion-ports.md)
- [ ] Vertical Slice Architecture — чем отличается от слоёв? Когда предпочтительнее? — [Vertical Slice](../../../architecture/application-design/04-vertical-slices.md)
- [ ] Dependency Rule — почему зависимости должны идти внутрь? — [Правило зависимостей](../../../architecture/application-design/03-dependency-rule.md)

---

## 11. Безопасность и Аутентификация

- [ ] Что такое Authentication vs Authorization?
- [ ] Как работает JWT? Header, Payload, Signature. Как верифицировать токен?
- [ ] Access Token vs Refresh Token — зачем нужны оба? Как реализовать rotation?
- [ ] Как отозвать JWT-токен? (token blocklist, short TTL + refresh, versioning)
- [ ] Что такое OAuth 2.0? Flows: Authorization Code, Client Credentials, Device Code
- [ ] Что такое OpenID Connect? Чем отличается от OAuth 2.0?
- [ ] Как настроить Auth в ASP.NET Core? `AddAuthentication`, `AddJwtBearer`, `[Authorize]`
- [ ] Что такое Policy-based authorization? Claims vs Roles — когда что использовать?
- [ ] Как защититься от CSRF, XSS, SQL Injection, Mass Assignment?
- [ ] Что такое CORS? Как настроить для SPA? Preflight requests

---

## 12. Кэширование

- [ ] Виды кэширования: In-Memory, Distributed (Redis), Response Cache, Output Cache — [backend/caching/01-cache-levels.md](../../../backend/caching/01-cache-levels.md)
- [ ] Что такое `IMemoryCache` vs `IDistributedCache`? Когда использовать каждый? — [backend/caching/06-dotnet-cache.md](../../../languages/csharp-dotnet/caching/05-dotnet-cache.md)
- [ ] Как работает Redis? Структуры данных (String, Hash, List, Set, Sorted Set) — [backend/caching/05-redis-basics.md](../../../backend/caching/05-redis-basics.md)
- [ ] Cache-aside vs Write-through vs Write-behind — паттерны инвалидации — [backend/caching/02-cache-strategies.md](../../../backend/caching/02-cache-strategies.md)
- [ ] Что такое cache stampede? Как защититься? (mutex lock, probabilistic early expiry) — [backend/caching/08-cache-problems.md](../../../backend/caching/07-cache-problems.md)
- [ ] `HybridCache` (.NET 9) — что это и как работает?
- [ ] HTTP кэширование: Cache-Control, ETag, Last-Modified, conditional requests

- [ ] Как возникает гонка заполнения кеша после инвалидации? Как помогают TTL, версии и Outbox? — [backend/caching/07-invalidation-consistency.md](../../../backend/caching/06-invalidation-consistency.md)
- [ ] Чем lease на Redis отличается от строгой блокировки? Как сделать атомарный rate limiter? — [backend/caching/09-practical-patterns.md](../../../backend/caching/08-practical-patterns.md)

---

## 13. Тестирование

- [ ] Unit vs Integration vs E2E тесты — пирамида тестирования. Где баланс? — [engineering/testing/01-test-pyramid-and-types.md](../../../engineering/testing/01-test-pyramid-and-types.md)
- [ ] Что такое mocking? `Mock<T>` в Moq — как настроить `Setup`, `Verify`? — [engineering/testing/03-test-doubles.md](../../../engineering/testing/03-test-doubles.md)
- [ ] Зачем использовать `Testcontainers`? Как написать интеграционный тест с реальной БД? — [engineering/testing/06-integration-tests.md](../../../languages/csharp-dotnet/testing/06-integration-tests.md)
- [ ] Как тестировать ASP.NET Core контроллеры? `WebApplicationFactory<T>`, `HttpClient` — [engineering/testing/06-integration-tests.md](../../../languages/csharp-dotnet/testing/06-integration-tests.md)
- [ ] Что такое Test Doubles: mock, stub, fake, spy, dummy — разница? — [engineering/testing/03-test-doubles.md](../../../engineering/testing/03-test-doubles.md)
- [ ] Как тестировать async-код? `async Task` тесты, `await Assert.ThrowsAsync` — [engineering/testing/02-aaa-first.md](../../../engineering/testing/02-aaa-first.md)
- [ ] Что такое Arrange-Act-Assert (AAA) паттерн? — [engineering/testing/02-aaa-first.md](../../../engineering/testing/02-aaa-first.md)
- [ ] Как тестировать EF Core? `InMemory` provider vs Testcontainers — почему второй лучше? — [engineering/testing/06-integration-tests.md](../../../languages/csharp-dotnet/testing/06-integration-tests.md)

- [ ] Почему 100% coverage не гарантирует качество? Что показывает mutation testing? — [engineering/testing/07-coverage-and-mutation.md](../../../engineering/testing/07-coverage-and-mutation.md)
- [ ] Как xUnit создаёт экземпляры классов и разделяет fixtures? Как избежать конфликтов при параллельном запуске? — [engineering/testing/08-xunit-internals.md](../../../languages/csharp-dotnet/testing/08-xunit-internals.md)
- [ ] Когда выбрать Test Data Builder, а когда Object Mother? — [engineering/testing/05-test-data.md](../../../engineering/testing/05-test-data.md)

---

## 14. Производительность и профилирование

- [ ] Как профилировать .NET приложение? dotnet-trace, dotnet-counters, PerfView
- [ ] Что такое `Span<T>` и `Memory<T>`? Как они избегают аллокаций?
- [ ] `ArrayPool<T>` и `MemoryPool<T>` — зачем нужны?
- [ ] Что такое `System.IO.Pipelines`? Когда использовать?
- [ ] Как избежать Garbage Pressure? Паттерны zero-allocation
- [ ] Что такое BenchmarkDotNet? Как правильно измерить производительность?
- [ ] HTTP/2 vs HTTP/3: что нового? Как включить в Kestrel?

---

## 15. Микросервисы и Messaging

- [ ] Монолит vs Микросервисы — когда переходить? Трейдоффы — [architecture/microservices/01-architecture-paradigms.md](../../../architecture/microservices/01-architecture-paradigms.md)
- [ ] Что такое API Gateway? Задачи: routing, rate limiting, auth, aggregation — [architecture/microservices/06-gateway-discovery.md](../../../architecture/microservices/06-gateway-discovery.md)
- [ ] Что такое Service Discovery? Consul, Kubernetes DNS — [architecture/microservices/06-gateway-discovery.md](../../../architecture/microservices/06-gateway-discovery.md)
- [ ] Паттерны межсервисной коммуникации: sync (HTTP/gRPC) vs async (messaging) — [architecture/microservices/02-communication.md](../../../architecture/microservices/02-communication.md)
- [ ] Что такое RabbitMQ? Exchange types (direct, fanout, topic, headers). Exactly-once delivery?
- [ ] Что такое Kafka? Topic, Partition, Consumer Group. Чем отличается от RabbitMQ?
- [ ] Что такое Saga Pattern? Choreography vs Orchestration — [architecture/microservices/05-saga-outbox.md](../../../architecture/microservices/05-saga-outbox.md)
- [ ] Что такое Circuit Breaker? Паттерн Bulkhead. Polly в .NET — [architecture/microservices/04-reliability.md](../../../architecture/microservices/04-reliability.md)
- [ ] Что такое Outbox Pattern? Как гарантировать доставку сообщений? — [architecture/microservices/05-saga-outbox.md](../../../architecture/microservices/05-saga-outbox.md)
- [ ] BFF, Service Mesh (Istio) — когда нужны? — [architecture/microservices/06-gateway-discovery.md](../../../architecture/microservices/06-gateway-discovery.md)
- [ ] Distributed Monolith, Chatty Services, Big Bang Rewrite — почему это антипаттерны? — [architecture/microservices/09-antipatterns.md](../../../architecture/microservices/09-antipatterns.md)
- [ ] Distributed Tracing: Trace, Span, W3C Trace Context — как OpenTelemetry связывает запрос через несколько сервисов? — [architecture/microservices/07-observability.md](../../../architecture/microservices/07-observability.md)
- [ ] RED и USE методы — какие метрики снимать с сервиса и с инфраструктуры? — [architecture/microservices/07-observability.md](../../../architecture/microservices/07-observability.md)

---

## 16. Docker и Kubernetes

- [ ] Что такое Docker? Чем контейнер отличается от VM?
- [ ] Как написать многоэтапный `Dockerfile` для .NET? Зачем multi-stage build? — [architecture/microservices/08-deployment.md](../../../architecture/microservices/08-deployment.md)
- [ ] Что такое Docker Compose? Как поднять приложение с БД и Redis?
- [ ] Что такое Kubernetes? Pod, Deployment, Service, Ingress — объясни связь — [architecture/microservices/08-deployment.md](../../../architecture/microservices/08-deployment.md)
- [ ] Liveness vs Readiness vs Startup probe — в чём разница? Как настроить? — [architecture/microservices/07-observability.md](../../../architecture/microservices/07-observability.md)
- [ ] Что такое ConfigMap и Secret в Kubernetes? — [architecture/microservices/08-deployment.md](../../../architecture/microservices/08-deployment.md)
- [ ] Rolling update vs Blue-Green vs Canary deployment — когда что применять? — [architecture/microservices/08-deployment.md](../../../architecture/microservices/08-deployment.md)

[Главная](../../README.md) → [Backend](../README.md) → [Database Internals](README.md) → Pessimistic и Optimistic Locking

# Pessimistic и Optimistic Locking

> MVCC защищает от конкуренции при чтении. Но когда нужно «прочитать — решить — записать» атомарно, нужны явные блокировки или версионирование.

## Содержание

- [Pessimistic Locking](#pessimistic-locking)
- [Границы блокировки](#границы-блокировки)
- [Режимы строчных блокировок](#режимы-строчных-блокировок)
- [Deadlock](#deadlock)
- [Optimistic Locking](#optimistic-locking)
- [Pessimistic vs Optimistic — выбор](#pessimistic-vs-optimistic--выбор)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)
- [Реализация](#реализация)

## Pessimistic Locking

Предполагает, что конфликты **вероятны** — строка блокируется при чтении. Конкурирующие транзакции ждут снятия блокировки.

```sql
-- SELECT FOR UPDATE: захватывает эксклюзивную блокировку на строки
-- Другие транзакции не могут изменить или заблокировать эти строки до COMMIT/ROLLBACK
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
COMMIT;
```

```mermaid
sequenceDiagram
    participant T1
    participant Row as Row (id=1)
    participant T2

    T1->>Row: SELECT FOR UPDATE → Lock acquired
    T2->>Row: SELECT FOR UPDATE → Blocked (waiting)
    T1->>Row: UPDATE balance
    T1->>Row: COMMIT → Lock released
    Row-->>T2: Lock acquired (T2 sees updated balance)
    T2->>Row: UPDATE balance
    T2->>Row: COMMIT
```

**Вариации `FOR UPDATE`:**

```sql
-- SKIP LOCKED: не ждёт заблокированные строки, пропускает их
-- Паттерн: очередь задач с конкурирующими воркерами
SELECT * FROM tasks
WHERE status = 'pending'
ORDER BY created_at
LIMIT 1
FOR UPDATE SKIP LOCKED;

-- NOWAIT: немедленная ошибка если строка заблокирована
-- ERROR: could not obtain lock on row in relation "products"
SELECT * FROM products WHERE id = 1 FOR UPDATE NOWAIT;
```

---

## Границы блокировки

Обычный SELECT не блокируется строчным FOR UPDATE: MVCC позволяет ему прочитать подходящую версию. Конкурирующий писатель или блокирующее чтение той же строки ждёт. После COMMIT блокировка исчезает; чтение и последующее решение должны находиться внутри одной транзакции.

SKIP LOCKED подходит для выдачи задач воркерам, но намеренно даёт неполный набор. Если пропущенную строку считать отсутствующим товаром или свободным лимитом, бизнес-правило окажется нарушено. После выбора задачи фиксируют её захват в той же транзакции, а долгую обработку выносят за её пределы.

## Режимы строчных блокировок

| Режим | Конфликтует с | Когда использовать |
|-------|--------------|-------------------|
| `FOR KEY SHARE` | `FOR UPDATE` | FK-проверки (автоматически PostgreSQL) |
| `FOR SHARE` | `FOR UPDATE`, `FOR NO KEY UPDATE` | Защитить строку от изменения, но не от читателей |
| `FOR NO KEY UPDATE` | `FOR SHARE`, `FOR NO KEY UPDATE`, `FOR UPDATE` | UPDATE без изменения ключа |
| `FOR UPDATE` | Все режимы | Полная эксклюзивная блокировка |

```mermaid
graph LR
    KS["FOR KEY SHARE"] -->|"не конфликтует"| S["FOR SHARE"]
    S -->|"не конфликтует"| KS
    KS -->|"не конфликтует"| NKU["FOR NO KEY UPDATE"]
    KS -->|"⚠️ конфликтует"| U["FOR UPDATE"]
    S -->|"⚠️ конфликтует"| NKU
    S -->|"⚠️ конфликтует"| U
    NKU -->|"⚠️ конфликтует"| U
    U -->|"⚠️ конфликтует со всеми"| KS
```

---

## Deadlock

Взаимная блокировка: T1 держит A и ждёт B; T2 держит B и ждёт A.

```mermaid
sequenceDiagram
    participant T1
    participant A as Row A
    participant B as Row B
    participant T2

    T1->>A: LOCK (acquired)
    T2->>B: LOCK (acquired)
    T1->>B: waiting...
    T2->>A: waiting...
    Note over T1,T2: DEADLOCK — PostgreSQL обнаруживает через lock graph
    Note over T2: PostgreSQL откатывает T2
    Note over T1: T1 получает блокировку B, продолжает
```

PostgreSQL автоматически обнаруживает deadlock через анализ графа ожидания и откатывает одну из транзакций с ошибкой:

```
ERROR: deadlock detected
DETAIL: Process 12345 waits for ShareLock on transaction 67890;
        blocked by process 67890.
HINT: See server log for query details.
```

**Профилактика deadlock:**
- Всегда блокировать строки в одном и том же порядке (например, по возрастанию `id`)
- Минимизировать время между блокировкой и `COMMIT`
- Выбирать ограниченное ожидание или `NOWAIT` по контракту; повторять транзакцию целиком после deadlock, не скрывая исчерпание попыток.

---

## Optimistic Locking

Предполагает, что конфликты **редки** — между чтением и записью не удерживается предварительная блокировка. Сам UPDATE берёт блокировки. При записи проверяется, не изменилась ли строка с момента чтения.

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

### Конфликт конкурентных изменений

Обновление с проверкой версии должно атомарно сравнить исходный токен и изменить строку. Если ни одна строка не обновлена, приложение решает: отклонить изменение, перечитать данные или выполнить явное слияние. Повтор без анализа может затереть чужое изменение.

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

## Pessimistic vs Optimistic — выбор

| Критерий | Pessimistic | Optimistic |
|---------|:----------:|:---------:|
| Уровень конкуренции | Высокий | Низкий |
| Риск deadlock | Есть | Возможен при записях нескольких строк |
| Повторы при конфликте | Возможны после deadlock/timeout | Возможны после несовпадения версии |
| Производительность при конкуренции | Ниже (ожидание) | Ниже (retry) |
| Производительность без конкуренции | Нормальная | Может быть выше: нет предварительного удержания lock |
| Сложность кода | Меньше | Больше (retry-логика) |

**Pessimistic — когда:** финансовые операции, инвентарь (остатки товаров), очереди задач с конкурирующими воркерами.

**Optimistic — когда:** пользовательский контент (редко редактируется одновременно), read-heavy системы, UI-формы.

---

## Подводные камни

**Долгие блокировки при pessimistic locking** — если транзакция держит `FOR UPDATE` и выполняет медленную операцию (HTTP-запрос, вычисления), все конкурирующие транзакции ждут. Никогда не делай внешних вызовов внутри транзакции с блокировкой.

**Optimistic locking + высокая конкуренция = retry storm** — если 100 транзакций одновременно читают и пытаются обновить одну запись, 99 получат конфликт. Retry экспоненциально усугубляет нагрузку. Измеряют частоту конфликтов; возможны сериализация операций по ключу, атомарный UPDATE или pessimistic locking. Сам по себе retry не устраняет конкуренцию.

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

## См. также

- [01-transaction-isolation.md](01-transaction-isolation.md) — уровни изоляции и их связь с блокировками
- [02-mvcc.md](02-mvcc.md) — почему читатели не блокируют писателей

## Реализация

[EF Core и .NET](../../languages/csharp-dotnet/data-access/10-locking.md).

---

← [MVCC в PostgreSQL](02-mvcc.md) · [Оглавление раздела](README.md) · [Индексы в PostgreSQL](04-indexes.md) →

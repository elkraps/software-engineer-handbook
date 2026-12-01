[Главная](../../README.md) → [Backend](../README.md) → [Database Internals](README.md) → Уровни изоляции транзакций

# Уровни изоляции транзакций

> Без изоляции параллельные транзакции ломают друг друга. Знать уровни — значит понимать, какой баг ты получишь в проде и почему.

## Содержание

- [Аномалии конкурентного доступа](#аномалии-конкурентного-доступа)
- [Четыре уровня изоляции](#четыре-уровня-изоляции)
- [Как PostgreSQL реализует уровни](#как-postgresql-реализует-уровни)
- [Serialization Anomaly и Write Skew](#serialization-anomaly-и-write-skew)
- [Что повторять после конфликта](#что-повторять-после-конфликта)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)
- [Реализация](#реализация)

## Аномалии конкурентного доступа

Без изоляции возникают четыре класса аномалий.

### Dirty Read

T2 читает незакоммиченные изменения T1. Если T1 откатится — T2 приняла решение на основе несуществующих данных.

```sql
-- T1 (не закоммичена)
UPDATE balance SET amount = 1000 WHERE id = 1;

-- T2 читает 1000 — но T1 ещё не закоммичена
SELECT amount FROM balance WHERE id = 1;  -- 1000 (грязно!)

-- T1 откатывается
ROLLBACK;
-- amount снова 500, но T2 уже решила что у клиента 1000
```

### Non-Repeatable Read

T1 дважды читает одну строку — получает разные значения, потому что T2 успела изменить её между чтениями.

```sql
-- T1, первое чтение
SELECT amount FROM balance WHERE id = 1;  -- 500

-- T2 делает UPDATE + COMMIT

-- T1, второе чтение той же строки
SELECT amount FROM balance WHERE id = 1;  -- 1000 (изменилось!)
```

### Phantom Read

T1 дважды выполняет запрос с условием — получает разный набор строк, потому что T2 вставила/удалила строки в промежутке.

```sql
-- T1, первый запрос
SELECT COUNT(*) FROM orders WHERE status = 'new';  -- 10

-- T2: INSERT INTO orders (status) VALUES ('new'); COMMIT;

-- T1, второй запрос
SELECT COUNT(*) FROM orders WHERE status = 'new';  -- 11 (фантом!)
```

### Serialization Anomaly

Результат параллельного выполнения не соответствует **ни одному** возможному последовательному порядку. Классический пример — **write skew**: обе транзакции читают общие данные, принимают решение, пишут в разные строки — итоговое состояние невозможно при последовательном выполнении.

```sql
-- Правило: не может быть меньше одного дежурного врача
-- Сейчас дежурят: doctor_a = on_call, doctor_b = on_call

-- T1: "если есть другой дежурный, я могу уйти"
SELECT COUNT(*) FROM doctors WHERE on_call = true;  -- 2, ОК
UPDATE doctors SET on_call = false WHERE id = 'doctor_a';

-- T2 параллельно: та же логика
SELECT COUNT(*) FROM doctors WHERE on_call = true;  -- 2, ОК
UPDATE doctors SET on_call = false WHERE id = 'doctor_b';

-- Итог: оба врача ушли, никто не дежурит — нарушение инварианта!
-- При любом последовательном порядке такого бы не случилось.
```

---

## Четыре уровня изоляции

SQL-стандарт определяет 4 уровня через то, какие аномалии они допускают:

```mermaid
graph TD
    RU["Read Uncommitted\nВсе аномалии возможны"]
    RC["Read Committed\nЗащита от Dirty Read"]
    RR["Repeatable Read\nЗащита от Dirty + Non-Repeatable"]
    S["Serializable\nВсе аномалии исключены"]

    RU -->|"строже"| RC
    RC -->|"строже"| RR
    RR -->|"строже"| S

    style RU fill:#ffcccc
    style RC fill:#ffe0b2
    style RR fill:#fff9c4
    style S fill:#c8e6c9
```

| Уровень | Dirty Read | Non-Repeatable | Phantom | Serialization Anomaly |
|---------|:----------:|:--------------:|:-------:|:---------------------:|
| Read Uncommitted | ✅ возможен | ✅ | ✅ | ✅ |
| Read Committed | ❌ нет | ✅ возможен | ✅ | ✅ |
| Repeatable Read | ❌ | ❌ нет | ✅ возможен* | ✅ |
| Serializable | ❌ | ❌ | ❌ нет | ❌ нет |

*В PostgreSQL Repeatable Read дополнительно защищает от фантомов — в отличие от стандарта SQL.

---

## Как PostgreSQL реализует уровни

```mermaid
sequenceDiagram
    participant App
    participant PG as PostgreSQL

    App->>PG: BEGIN TRANSACTION ISOLATION LEVEL READ COMMITTED
    PG-->>App: OK

    loop Каждый SELECT
        App->>PG: SELECT ...
        PG->>PG: Создаёт новый snapshot на момент этого оператора
        PG-->>App: результат актуален на момент SELECT
    end

    App->>PG: COMMIT
```

**Read Committed (дефолт):** каждый `SELECT` получает новый snapshot — видит все изменения, закоммиченные к началу *этого оператора*.

**Repeatable Read:** snapshot фиксируется первым оператором, не управляющим транзакцией, а не самим `BEGIN`. Повторные чтения сохраняют снимок; собственные изменения видны. MVCC не отменяет блокировки записей.

**Serializable:** PostgreSQL использует **SSI (Serializable Snapshot Isolation)** — обнаруживает опасные зависимости между транзакциями и откатывает транзакцию с ошибкой `ERROR: could not serialize access due to read/write dependencies`.

```sql
-- Установка уровня
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ;
SELECT ...;
COMMIT;

-- Alternative: set the level inside an explicit transaction
BEGIN;
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
-- Execute reads and writes here.
COMMIT;
```

**Read Uncommitted в PostgreSQL:** де-факто работает как Read Committed — PostgreSQL не реализует грязное чтение. Указание этого уровня не вызывает ошибки, но поведение идентично RC.

---

## Serialization Anomaly и Write Skew

Write skew — самая коварная аномалия: нет конфликта записи (транзакции пишут в разные строки), но нарушается инвариант сразу нескольких строк; проверка версии одной строки не защищает весь набор.

```sql
-- Защита от write skew
BEGIN TRANSACTION ISOLATION LEVEL SERIALIZABLE;

SELECT COUNT(*) FROM doctors WHERE on_call = true;
UPDATE doctors SET on_call = false WHERE id = 'doctor_a';

COMMIT;
-- При write skew PostgreSQL сам откатит одну из транзакций:
-- ERROR: could not serialize access due to read/write dependencies among transactions
```

Альтернатива — общий протокол блокировок всех участвующих писателей, например блокировка одной строки расписания перед изменением дежурств. Блокировка только своей строки врача не устраняет показанный write skew.

---

## Что повторять после конфликта

При serialization failure откатывается текущая попытка; повторяют **всю транзакцию**, включая чтение, проверку правила и запись. Повтор одного последнего UPDATE использовал бы решение, принятое на старом снимке. Число попыток и общий срок операции ограничивают; исчерпание возвращают вызывающему коду как явный конфликт.

Вызов оплаты или отправленное письмо rollback БД не отменяет. Такие эффекты требуют отдельного протокола, например записи намерения в той же транзакции и последующей доставки через outbox. После потери соединения во время COMMIT исход может быть неизвестен: перед повтором нужна проверка результата или идемпотентный идентификатор операции.

## Подводные камни

**Дефолтный уровень — Read Committed:** большинство аномалий Non-Repeatable Read в реальных системах не критичны, но выбор защиты определяется инвариантом: атомарное условное обновление, ограничение БД, токен версии, общий lock или Serializable. Один стабильный snapshot ещё не исключает write skew.

**Serializable — не бесплатный:** при высокой конкуренции SSI может откатывать транзакции. Нужна retry-логика на стороне приложения.

**SET TRANSACTION выполняют вовремя:** PostgreSQL запрещает менять уровень после первого запроса или изменения данных; это ошибка, а не молчаливое игнорирование.

**ORM не заменяет явную границу транзакции:** один `SaveChanges` и последовательность нескольких чтений/записей имеют разные границы. [Практика EF Core](../../languages/csharp-dotnet/data-access/09-transaction-isolation.md).

---

## См. также

- [02-mvcc.md](02-mvcc.md) — как PostgreSQL реализует изоляцию через версии строк
- [03-locking.md](03-locking.md) — когда MVCC не достаточно и нужны явные блокировки

## Реализация

[EF Core и .NET](../../languages/csharp-dotnet/data-access/09-transaction-isolation.md).

---

[Оглавление раздела](README.md) · [MVCC в PostgreSQL](02-mvcc.md) →

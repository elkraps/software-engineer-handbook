[Главная](../../README.md) → [Backend](../README.md) → [Database Internals](README.md) → MVCC в PostgreSQL

# MVCC в PostgreSQL

> MVCC — причина того, что читатели не блокируют писателей. Понять это — значит понять, откуда берётся table bloat и почему долгая транзакция убивает производительность.

## Содержание

- [Что такое MVCC и зачем](#что-такое-mvcc-и-зачем)
- [Системные поля каждой строки](#системные-поля-каждой-строки)
- [Как работает UPDATE](#как-работает-update)
- [Snapshot — снимок видимости](#snapshot--снимок-видимости)
- [Когда старая версия ещё нужна](#когда-старая-версия-ещё-нужна)
- [VACUUM и мёртвые строки](#vacuum-и-мёртвые-строки)
- [Transaction ID Wraparound](#transaction-id-wraparound)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Что такое MVCC и зачем

**MVCC (Multi-Version Concurrency Control)** — техника, при которой каждая версия строки хранится отдельно. Пока одна транзакция читает строку, другая может её обновить — обычное чтение использует доступную ему версию. Блокирующие чтения, DDL и конкурирующие записи по-прежнему могут ждать.

```mermaid
graph LR
    subgraph "Без MVCC (блокировки)"
        W1[Writer] -->|"блокирует"| Row1[(Row)]
        R1[Reader] -->|"ждёт"| Row1
    end

    subgraph "С MVCC"
        W2[Writer] -->|"создаёт новую версию"| New[(Row v2)]
        R2[Reader] -->|"читает старую версию"| Old[(Row v1)]
    end
```

PostgreSQL **не обновляет строку на месте** — каждый `UPDATE` создаёт новую физическую версию строки (tuple) и помечает старую как удалённую.

---

## Системные поля каждой строки

Каждая строка в PostgreSQL содержит скрытые системные поля:

| Поле | Тип | Назначение |
|------|-----|-----------|
| `xmin` | `xid` (32-bit) | ID транзакции, **создавшей** эту версию |
| `xmax` | `xid` | ID транзакции, **удалившей/обновившей** эту версию (0 обычно означает отсутствие удаляющей транзакции; учитываются также status/flags) |
| `ctid` | `(page, offset)` | Физическое местоположение на диске |
| `cmin/cmax` | `cid` | Порядковый номер команды внутри транзакции |

```sql
SELECT xmin, xmax, ctid, id, name
FROM products
WHERE id = 1;

--  xmin | xmax | ctid  | id | name
-- ------+------+-------+----+------
--  1234 |    0 | (0,1) |  1 | Laptop
-- xmax = 0 → строка жива, никем не удалена
```

---

## Как работает UPDATE

```mermaid
sequenceDiagram
    participant TX as Transaction xid=200
    participant Heap as Heap (disk)

    Note over Heap: Строка: xmin=100, xmax=0, name='Laptop'

    TX->>Heap: UPDATE name = 'Gaming Laptop' WHERE id = 1

    Heap->>Heap: Помечает старую версию: xmax = 200
    Heap->>Heap: Создаёт новую версию: xmin=200, xmax=0, name='Gaming Laptop'

    TX->>Heap: COMMIT

    Note over Heap: Обе версии живут на диске до VACUUM
```

После `UPDATE` на диске физически существуют **две** версии строки:
```
Старая: (xmin=100, xmax=200, id=1, name='Laptop')        ← dead tuple
Новая:  (xmin=200, xmax=0,   id=1, name='Gaming Laptop') ← live tuple
```

Удалённая (dead) версия остаётся на диске и занимает место до прихода VACUUM.

---

## Snapshot — снимок видимости

При получении снимка (первым оператором при Repeatable Read либо каждым оператором при Read Committed) PostgreSQL создаёт **snapshot**:

```
Snapshot = {
  xmin: нижняя граница активных xid снимка
         (более старые транзакции завершились: commit ИЛИ abort)
  xmax: xid следующей транзакции
         (все транзакции с xid >= xmax ещё не стартовали)
  xip:  список xid активных транзакций между xmin и xmax
}
```

**Правила видимости строки для snapshot:**

```mermaid
flowchart TD
    S{Строка (xmin, xmax)}
    S -->|"xmin < snapshot.xmin\nИ xmax = 0"| V1[Видима\nсоздана до snapshot, жива]
    S -->|"xmin в xip (активная)"| V2[Не видима\nтранзакция ещё не завершила запись]
    S -->|"xmax закоммичен\nИ xmax < snapshot.xmax"| V3[Не видима\nудалена до snapshot]
    S -->|"xmax в xip (активная)"| V4[Видима\nудаление не завершено]
```

**Практически:**
- Read Committed: новый snapshot на каждый `SELECT` → видит последние закоммиченные данные
- Repeatable Read: snapshot фиксируется первым оператором, не управляющим транзакцией → сохраняет этот снимок

```sql
-- Проверить текущий xid транзакции
SELECT txid_current();

-- Проверить текущий snapshot
SELECT txid_current_snapshot();
-- Пример вывода: 100:105:101,103
-- xmin=100, xmax=105, активные=[101,103]
```

---

## Когда старая версия ещё нужна

T1 читает цену 100 в Repeatable Read. T2 меняет цену на 120 и фиксирует изменение. Новая транзакция видит 120, а повторное чтение T1 — 100. Старая версия ещё нужна T1, поэтому сам факт COMMIT T2 не делает её немедленно удаляемой. После завершения удерживающих снимков VACUUM сможет освободить место для повторного использования.

Схема snapshot и системные поля — учебная модель: реальная проверка учитывает commit/abort status, собственные команды, заморозку и блокировки/MultiXact. По одному `xmax != 0` нельзя объявить видимую строку удалённой.

## VACUUM и мёртвые строки

Dead tuples накапливаются после каждого `UPDATE` и `DELETE`. Если их не убирать — **table bloat** (раздувание таблицы).

```mermaid
graph TD
    subgraph "Таблица с bloat"
        Live["🟢 Live tuples (актуальные строки)"]
        Dead["🔴 Dead tuples (старые версии)"]
        Free["⬜ Free space (пусто)"]
        Live --- Dead --- Free
    end

    VACUUM -->|"убирает dead tuples"| Dead
    VF["VACUUM FULL"] -->|"переписывает таблицу\nвозвращает место ОС"| Dead
```

| Команда | Что делает | Блокировка |
|---------|-----------|-----------|
| `VACUUM` | Убирает dead tuples, помечает место как доступное для повторного использования (не возвращает ОС) | SHARE UPDATE EXCLUSIVE; обычный DML может идти параллельно |
| `VACUUM FULL` | Переписывает таблицу полностью, возвращает место ОС | ACCESS EXCLUSIVE (блокирует всё!) |
| `ANALYZE` | Обновляет статистику для query planner | SHARE UPDATE EXCLUSIVE |
| `VACUUM ANALYZE` | Оба действия за раз | SHARE UPDATE EXCLUSIVE |

**autovacuum** — фоновый процесс, запускает VACUUM/ANALYZE автоматически по достижении порогов (настраиваются через `autovacuum_vacuum_threshold`, `autovacuum_vacuum_scale_factor`).

```sql
-- Посмотреть dead tuples по таблицам
SELECT relname, n_live_tup, n_dead_tup,
       round(n_dead_tup::numeric / nullif(n_live_tup, 0) * 100, 1) AS dead_pct,
       last_autovacuum
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC;
```

---

## Transaction ID Wraparound

`xid` имеет пространство из 2³² значений; сравнение возраста использует половину кольца, около 2³¹ транзакций. При переполнении (wraparound) старые транзакции становятся «новее» текущих — PostgreSQL перестаёт понимать, какие строки видимы.

```mermaid
graph LR
    subgraph "xid space (32-bit кольцо)"
        direction LR
        Old["Старые xid\n(прошлые)"] -->|"2 млрд транзакций"| Current["Текущий xid"]
        Current -->|"ещё 2 млрд"| Danger["⚠️ Wraparound!\nстарые > текущего"]
    end
```

**Защита через FREEZE:** autovacuum замораживает строки — помечает старые версии как frozen (в современных PostgreSQL это флаг, исходный xmin обычно сохраняется). Замороженные строки видимы для всех транзакций независимо от xid.

```sql
-- Посмотреть возраст транзакций (сколько до wraparound)
SELECT datname, age(datfrozenxid) AS xid_age
FROM pg_database
ORDER BY xid_age DESC;
-- age() > 1.5 млрд — критическая зона, нужен срочный VACUUM FREEZE
```

**Признак надвигающейся проблемы:** PostgreSQL выдаёт предупреждение в логах при приближении к wraparound threshold. При достижении `autovacuum_freeze_max_age` (дефолт 200 млн) — autovacuum принудительно запускает VACUUM FREEZE на таблице.

---

## Подводные камни

**Старый горизонт видимости задерживает очистку.** VACUUM сохраняет версии, которые ещё могут понадобиться снимкам. Длительные транзакции и replication slots могут удерживать этот горизонт; это не означает, что любая открытая транзакция запрещает удалить все изменённые за её время строки.

```sql
-- Найти долгие транзакции
SELECT pid, now() - pg_stat_activity.query_start AS duration, query
FROM pg_stat_activity
WHERE state != 'idle'
  AND now() - pg_stat_activity.query_start > interval '5 minutes'
ORDER BY duration DESC;
```

**Idle in transaction** — открытая транзакция без выполняющегося запроса. Она может удерживать locks и, в зависимости от уровня и уже выполненных команд, snapshot/горизонт видимости. Проверяй `xact_start`, `backend_xmin` и ожидания, а не только время последнего запроса.

**VACUUM FULL = риск.** Требует ACCESS EXCLUSIVE lock — таблица недоступна на время выполнения. Переписывание требует отдельного окна и оценки блокировок, свободного места и длительности; автоматической безопасной замены одной командой нет.

**Bloat на write-heavy таблицах** — даже при работающем autovacuum может накапливаться, если скорость появления dead tuples превышает скорость VACUUM. Решение: увеличить частоту/параллельность autovacuum для конкретной таблицы:

```sql
ALTER TABLE orders SET (
    autovacuum_vacuum_scale_factor = 0.01,  -- 1% вместо дефолтных 20%
    autovacuum_vacuum_cost_delay = 2        -- менее агрессивный throttling
);
```

---

## См. также

- [01-transaction-isolation.md](01-transaction-isolation.md) — уровни изоляции, которые MVCC реализует
- [03-locking.md](03-locking.md) — когда MVCC недостаточно и нужны явные блокировки
- [09-query-optimization.md](09-query-optimization.md) — VACUUM ANALYZE и его влияние на query planner

---

← [Уровни изоляции транзакций](01-transaction-isolation.md) · [Оглавление раздела](README.md) · [Pessimistic и Optimistic Locking](03-locking.md) →

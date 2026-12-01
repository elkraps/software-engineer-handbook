[Главная](../../README.md) → [Backend](../README.md) → [Database Internals](README.md) → Репликация в PostgreSQL

# Репликация в PostgreSQL

> Репликация — это не backup. Это масштабирование чтения и основа HA. WAL обеспечивает восстановление и physical replication; сохранность подтверждённых данных зависит также от настроек flush, хранилища и выбранного failover.

## Содержание

- [Master-Replica топология](#master-replica-топология)
- [WAL — Write-Ahead Log](#wal--write-ahead-log)
- [Streaming Replication (Physical)](#streaming-replication-physical)
- [Синхронная vs асинхронная репликация](#синхронная-vs-асинхронная-репликация)
- [Когда запись уже видна на реплике](#когда-запись-уже-видна-на-реплике)
- [Logical Replication](#logical-replication)
- [Physical vs Logical — сравнение](#physical-vs-logical--сравнение)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Master-Replica топология

```mermaid
graph LR
    WC[Write Client] --> P[(Primary\nread + write)]
    P -->|"WAL stream"| R1[(Replica 1\nread-only)]
    P -->|"WAL stream"| R2[(Replica 2\nread-only)]
    RC1[Read Client] --> R1
    RC2[Read Client] --> R2
    Analytics[Analytics] --> R2
```

**Primary (Master):** единственный узел, принимающий записи. Генерирует WAL.

**Replica (Standby):** применяет WAL от primary в режиме recovery. Обслуживает read-only запросы (`hot_standby = on`).

**Преимущества репликации:**
- Горизонтальное масштабирование читающих запросов
- Основа для HA (failover при падении primary)
- Аналитические запросы не нагружают primary

---

## WAL — Write-Ahead Log

**WAL (Write-Ahead Log)** фиксирует изменения журналируемых объектов. WAL, необходимый для восстановления изменённой страницы, должен попасть на устойчивое хранилище раньше самой страницы. При `fsync=on` и обычном синхронном локальном commit подтверждение ждёт flush WAL, но не обязательно записи всех heap-страниц.

```mermaid
sequenceDiagram
    participant Client
    participant WAL as WAL Buffer
    participant Disk as WAL on Disk
    participant Heap as Heap (Table)

    Client->>WAL: INSERT INTO orders (...)
    WAL->>Disk: fsync (WAL record)
    Disk-->>Client: COMMIT OK
    Note over Heap: async background: checkpoint writes heap
```

Схема показывает типичный путь commit; heap-страницы могут сбрасываться и до COMMIT при соблюдении write-ahead правила. Если БД упадёт после COMMIT — WAL восстановит heap при следующем старте.

**Структура WAL:**
- Разбит на сегменты по 16MB (настраивается `wal_segment_size`)
- Каждая запись имеет **LSN (Log Sequence Number)** — монотонно возрастающий 64-bit указатель
- Хранится в `$PGDATA/pg_wal/`

```sql
-- Текущий LSN на primary
SELECT pg_current_wal_lsn();
-- → 0/15000000

-- Текущий LSN на replica
SELECT pg_last_wal_receive_lsn(), pg_last_wal_replay_lsn();

-- Отставание реплики в байтах
-- Run on the primary: compare its position with a connected standby replay position.
SELECT application_name,
       pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS replay_lag_bytes
FROM pg_stat_replication;
```

---

## Streaming Replication (Physical)

**Physical replication** — побайтовое копирование WAL-потока. Реплика применяет те же WAL-записи, что primary записал на диск.

```mermaid
sequenceDiagram
    participant Primary
    participant WS as WAL Sender\n(walsender process)
    participant WR as WAL Receiver\n(walreceiver process)
    participant Replica

    Primary->>WS: Новые WAL records
    WS->>WR: Стримит WAL по TCP
    WR->>Replica: Записывает WAL на диск реплики
    Replica->>Replica: startup process применяет WAL к heap
    Replica-->>WS: Feedback (LSN подтверждения)
```

**Конфигурация на primary (`postgresql.conf`):**
```ini
wal_level = replica        # минимум для репликации
max_wal_senders = 10       # максимум одновременных реплик
wal_keep_size = 1GB        # сколько WAL хранить для отставших реплик
```

**Конфигурация на replica:**
```ini
# postgresql.conf
hot_standby = on           # разрешить read-only запросы на replica

# postgresql.conf (PG 12+); standby.signal enables standby mode
primary_conninfo = 'host=primary-host port=5432 user=replication'
```

```sql
-- Создать replication user на primary
CREATE ROLE replication LOGIN REPLICATION;

-- Посмотреть активные реплики
SELECT client_addr, state, sent_lsn, write_lsn, flush_lsn, replay_lsn,
       pg_wal_lsn_diff(sent_lsn, replay_lsn) AS lag_bytes
FROM pg_stat_replication;
```

---

## Синхронная vs асинхронная репликация

```mermaid
sequenceDiagram
    participant Client
    participant Primary
    participant Replica

    Note over Client,Replica: Асинхронная (default)
    Client->>Primary: COMMIT
    Primary->>Primary: WAL fsync
    Primary-->>Client: OK (не ждёт реплику)
    Primary-)Replica: WAL stream (async)

    Note over Client,Replica: Синхронная (synchronous_commit = on)
    Client->>Primary: COMMIT
    Primary->>Primary: WAL fsync
    Primary->>Replica: WAL stream
    Replica-->>Primary: ACK (WAL flushed)
    Primary-->>Client: OK (только после ACK от реплики)
```

| | Синхронная | Асинхронная |
|--|:----------:|:-----------:|
| Primary ждёт | Подтверждения от реплики | Нет |
| Риск потери подтверждённых транзакций | Зависит от уровня ACK и выбора сохранившего подтверждение узла | Отставание не ограничено несколькими секундами автоматически |
| Latency COMMIT | Выше (+ roundtrip до реплики) | Ниже |
| Когда использовать | Финансы, критические данные | Аналитика, read replicas |

**RPO (Recovery Point Objective)** — максимально допустимые потери данных при аварии.
**RTO (Recovery Time Objective)** — максимально допустимое время восстановления.

```ini
# Синхронная репликация
synchronous_commit = on
synchronous_standby_names = 'replica1'  # ждать именно эту реплику

# Или: ждать хотя бы 1 из 2
synchronous_standby_names = 'ANY 1 (replica1, replica2)'

# remote_write: primary waits for the standby OS write, not durable flush or replay
synchronous_commit = remote_write
```

**`synchronous_commit` уровни:**
- `off` — WAL не ждёт даже local fsync (максимальная производительность, риск потери данных при crash)
- `local` — ждёт local fsync, не ждёт реплику
- `remote_write` — ждёт запись WAL в файловую систему ОС реплики, без гарантии устойчивости при отказе её ОС
- `on` — ждёт flush WAL на диск реплики
- `remote_apply` — ждёт применения WAL (строки видны на реплике)

---

## Когда запись уже видна на реплике

Клиент создал заказ на primary и сразу открыл его через read replica. Receive LSN означает получение WAL, flush — сохранение, replay — применение. Полученная запись ещё не обязана участвовать в SELECT до replay.

Для read-after-write можно читать с primary либо ждать нужной позиции применения на выбранной реплике. `remote_apply` относится к подтверждающим синхронным standby, а не ко всем узлам пула. Существующий Repeatable Read snapshot сам по себе не обновится после ожидания. Синхронность настраивают вместе с `synchronous_standby_names`; RPO/RTO — цели восстановления, которые проверяют сценарием отказа, а не одним флагом.

## Logical Replication

**Logical replication** — репликация изменений на уровне строк (INSERT/UPDATE/DELETE событий), а не байт WAL.

```mermaid
graph LR
    P[(Primary\nPublisher)] -->|"Logical decoding\nINSERT/UPDATE/DELETE events"| LD[WAL sender\nlogical]
    LD -->|"TCP"| S[(Replica\nSubscriber)]

    style P fill:#fff9c4
    style S fill:#c8e6c9
```

**Паттерн: Pub/Sub**

```sql
-- На PRIMARY — создаём publication
CREATE PUBLICATION pub_orders
FOR TABLE orders, order_items;

-- Можно с фильтром (PostgreSQL 15+)
CREATE PUBLICATION pub_active_orders
FOR TABLE orders
WHERE (status != 'archived');

-- На REPLICA — создаём subscription
CREATE SUBSCRIPTION sub_orders
CONNECTION 'host=primary-host port=5432 dbname=shop user=replication'
PUBLICATION pub_orders;

-- Посмотреть статус subscription
SELECT subname, pid, received_lsn, latest_end_lsn
FROM pg_stat_subscription;
```

**Применения logical replication:**
- Репликация отдельных таблиц (не всей БД)
- Снижение downtime при major version upgrade (переключение и ограничения схемы планируют отдельно) (реплицировать на новую версию)
- CDC (Change Data Capture) для потоковой обработки через Debezium
- Реплицировать в другую СУБД через logical decoding plugins

---

## Physical vs Logical — сравнение

| | Physical (Streaming) | Logical |
|--|:-------------------:|:-------:|
| Что реплицируется | Байты WAL (всё) | Строки (DML события) |
| Granularity | Весь кластер PostgreSQL | Отдельные таблицы, строки |
| Cross-version | Нет (идентичные major versions) | Да (разные major versions) |
| Фильтрация | Нет | Можно WHERE (PG 15+) |
| DDL реплицируется | Да (автоматически) | Нет (нужно вручную) |
| Overhead | Меньше | Больше (logical decoding) |
| Failover | Встроен в Patroni | Сложнее |
| Типичное использование | HA, read replicas | CDC, upgrade, ETL |

---

## Подводные камни

**Replication slots и WAL накопление.** Если реплика отстаёт, primary держит WAL-сегменты (через replication slot). При длительной недоступности реплики WAL накапливается и может заполнить диск:

```sql
-- Посмотреть replication slots и накопленный WAL
SELECT slot_name, active, restart_lsn,
       pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn) AS lag_bytes
FROM pg_replication_slots;

-- Удалить неактивный слот (если реплика не вернётся)
SELECT pg_drop_replication_slot('slot_name');
```

**Logical replication не реплицирует DDL.** `ALTER TABLE`, `CREATE INDEX`, `DROP COLUMN` — нужно выполнять вручную на обоих серверах. При несоответствии схем subscription ломается.

**Hot standby конфликты.** Если реплика выполняет долгий запрос, а standby применяет WAL с vacuum/удалением строк, которые читает запрос — возникает конфликт. PostgreSQL отменяет запрос на реплике:
```
ERROR: canceling statement due to conflict with recovery
```
Компромисс: больший delay увеличивает отставание, а `hot_standby_feedback` может задержать очистку на primary и увеличить bloat.

**Асинхронная репликация = stale reads.** После failover на реплику — клиент может увидеть данные, которые первичный сервер записал, но реплика не успела применить. Важно это учитывать в бизнес-логике.

---

## См. также

- [08-high-availability.md](08-high-availability.md) — Patroni автоматизирует failover поверх streaming replication
- [06-sharding.md](06-sharding.md) — репликация внутри каждого шарда

---

← [Шардирование](06-sharding.md) · [Оглавление раздела](README.md) · [High Availability: Patroni, pgBouncer, Raft](08-high-availability.md) →

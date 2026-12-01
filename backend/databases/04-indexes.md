[Главная](../../README.md) → [Backend](../README.md) → [Database Internals](README.md) → Индексы в PostgreSQL

# Индексы в PostgreSQL

> Без индекса — Seq Scan по всей таблице. С неправильным индексом — bloat и write amplification. Знать устройство B-tree — значит делать индексы, а не угадывать их.

## Содержание

- [Зачем индексы и что такое Seq Scan](#зачем-индексы-и-что-такое-seq-scan)
- [B-tree — основная структура](#b-tree--основная-структура)
- [Clustered vs Non-Clustered](#clustered-vs-non-clustered)
- [Типы индексов PostgreSQL](#типы-индексов-postgresql)
- [Composite Index и Left-Prefix Rule](#composite-index-и-left-prefix-rule)
- [Covering Index (INCLUDE)](#covering-index-include)
- [Partial Index](#partial-index)
- [HOT Update и Write Amplification](#hot-update-и-write-amplification)
- [Функциональные индексы](#функциональные-индексы)
- [Проверка индекса на конкретном запросе](#проверка-индекса-на-конкретном-запросе)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Зачем индексы и что такое Seq Scan

Без индекса поиск строки требует **Sequential Scan** — перебор всей таблицы страница за страницей. Число физических чтений зависит от размера строк, страниц и кеша.

Индекс — отдельная структура данных с отсортированными значениями ключевых столбцов и указателями (`ctid`) на соответствующие строки в heap.

```mermaid
graph LR
    subgraph "Без индекса (Seq Scan)"
        Q1[Query: id=42] -->|"читает все страницы"| T1[(Table\n1M rows)]
    end

    subgraph "С индексом (Index Scan)"
        Q2[Query: id=42] --> I[(B-tree Index)]
        I -->|"ctid → страница(2, строка 7)"| T2[(Table\nодна страница)]
    end
```

---

## B-tree — основная структура

**B-tree (Balanced Tree)** — сбалансированное дерево поиска. Все листовые узлы на одной глубине. Каждый узел = одна страница диска (~8KB).

```mermaid
graph TD
    Root["Root: [30 | 70]"]
    Root --> L1["Internal: [10 | 20]"]
    Root --> L2["Internal: [40 | 60]"]
    Root --> L3["Internal: [80 | 90]"]
    L1 --> D1["Leaf: 10→(0,1)"]
    L1 --> D2["Leaf: 20→(0,2)"]
    L2 --> D3["Leaf: 40→(1,1)"]
    L2 --> D4["Leaf: 60→(1,2)"]
    L3 --> D5["Leaf: 80→(2,1)"]
    L3 --> D6["Leaf: 90→(2,2)"]

    style Root fill:#ffd54f
    style L1 fill:#fff9c4
    style L2 fill:#fff9c4
    style L3 fill:#fff9c4
```

**Почему не бинарное дерево?**

- Бинарное дерево имеет до двух дочерних узлов; число уровней растёт примерно как log₂(N).
- B-tree хранит много ключей на странице, поэтому ветвление выше и уровней меньше. Фактическая ёмкость зависит от размера ключей и заполнения; число уровней не равно числу физических disk I/O из-за кеша и последующего чтения heap.

B-tree поддерживает: `=`, `<`, `>`, `<=`, `>=`, `BETWEEN`, `LIKE 'prefix%'`, `ORDER BY`, `UNIQUE`.

B-tree **не поддерживает**: `LIKE '%suffix'`, regex, полнотекстовый поиск, геоданные, `@>` (containment).

---

## Clustered vs Non-Clustered

### SQL Server

- **Clustered Index** — физический порядок строк таблицы == порядок индекса. Данные в листьях — сами строки. Один на таблицу (обычно PRIMARY KEY).
- **Non-Clustered Index** — отдельная структура; в листьях — указатели на строки clustered index или heap.

```
Clustered:     B-tree leaf = actual row data
Non-Clustered: B-tree leaf = {key, row_locator → clustered/heap}
```

### PostgreSQL

В PostgreSQL **нет clustered index** в смысле SQL Server — все индексы heap-based. Команда `CLUSTER table USING index` физически переупорядочивает heap **один раз**, но порядок не поддерживается автоматически при последующих insert/update.

**Следствие:** обычный Index Scan обращается к heap по найденным ссылкам; страницы могут быть в кеше. Выгодность зависит от селективности, корреляции и стоимости чтения, а не универсального порога 5–10%.

---

## Типы индексов PostgreSQL

| Тип | Структура | Операции | Когда использовать |
|-----|-----------|----------|-------------------|
| **B-tree** | Сбалансированное дерево | `=`, `<`, `>`, `BETWEEN`, `LIKE 'x%'`, `ORDER BY` | Большинство случаев |
| **Hash** | Хеш-таблица | Только `=` | Точный поиск, высокая кардинальность |
| **GiST** | Generalized Search Tree | Геометрия, диапазоны, полнотекст | PostGIS, `tsrange`, `&&` |
| **GIN** | Generalized Inverted Index | Массивы, JSONB, `tsvector` | `@>`, `&&`, полнотекстовый поиск |
| **BRIN** | Block Range Index | `<`, `>`, диапазоны | Огромные таблицы с физической корреляцией (logs, time-series) |
| **SP-GiST** | Space-Partitioned GiST | Геометрия, IP-адреса | `inet`, точки, многоугольники |

```sql
-- GIN для JSONB
CREATE INDEX idx_product_meta ON products USING GIN (metadata);
SELECT * FROM products WHERE metadata @> '{"color": "red"}';

-- GIN для полнотекстового поиска
CREATE INDEX idx_search ON products
    USING GIN (to_tsvector('russian', description));
SELECT * FROM products
WHERE to_tsvector('russian', description) @@ to_tsquery('russian', 'ноутбук');

-- BRIN для таблицы логов (строки вставляются по возрастанию времени)
-- Хранит min/max created_at для каждых 128 страниц ; размер зависит от данных и настройки
CREATE INDEX idx_logs_time ON logs USING BRIN (created_at);
```

**GIN vs GiST для полнотекста:**
- GIN: быстрее поиск, медленнее обновление, больше места
- GiST: медленнее поиск, быстрее обновление, поддерживает нечёткий поиск

---

## Composite Index и Left-Prefix Rule

В PostgreSQL 16 B-tree `(a, b, c)` эффективнее ограничивает диапазон при условиях на левые столбцы. Без них использование возможно, но может потребоваться просмотр всего индекса:

```mermaid
graph TD
    IDX["INDEX (user_id, status, created_at)"]
    IDX -->|"✅ использует полностью"| Q1["WHERE user_id=5\nAND status='new'\nAND created_at>'2024-01-01'"]
    IDX -->|"✅ использует частично (user_id + status)"| Q2["WHERE user_id=5\nAND status='new'"]
    IDX -->|"✅ только user_id"| Q3["WHERE user_id=5"]
    IDX -->|"⚠️ нет узкого диапазона по левому столбцу"| Q4["WHERE status='new'"]
    IDX -->|"⚠️ нет узкого диапазона по левому столбцу"| Q5["WHERE created_at>'2024-01-01'"]
```

```sql
CREATE INDEX idx_orders ON orders (user_id, status, created_at);

-- ✅ Полный Index Scan
SELECT * FROM orders WHERE user_id=5 AND status='new' AND created_at>'2024-01-01';

-- ✅ Partial Index Scan (user_id + status)
SELECT * FROM orders WHERE user_id=5 AND status='new';

-- ✅ Только user_id
SELECT * FROM orders WHERE user_id=5;

-- The planner may prefer Seq Scan: the leading column is unconstrained.
SELECT * FROM orders WHERE status='new';
```

**Порядок столбцов:**
1. Условия равенства и реальные сочетания запросов — основа выбора ведущих столбцов; правило «самая высокая кардинальность всегда первой» недостаточно.
2. Столбцы с диапазонами `<`, `>` — после всех `=`
3. Столбцы из `ORDER BY` — в том же порядке для Index Scan без сортировки

---

## Covering Index (INCLUDE)

Если индекс поддерживает Index Only Scan и содержит все нужные значения, такой план возможен. Для страниц без all-visible отметки visibility map всё ещё требуются Heap Fetches.

```sql
-- Запрос
SELECT name, price FROM products WHERE category_id = 5;

-- Обычный индекс: Index Scan + Heap Fetch для каждой строки
CREATE INDEX idx_category ON products (category_id);

-- Covering index permits Index Only Scan; visibility may still require heap fetches.
CREATE INDEX idx_category_covering ON products (category_id)
INCLUDE (name, price);
-- category_id — в B-tree (для поиска)
-- name, price — только в листьях (не участвуют в key lookup, не увеличивают глубину)
```

`INCLUDE` появился в PostgreSQL 11. Отличие от `(category_id, name, price)`: INCLUDE-столбцы не участвуют в сравнениях, не участвуют в поисковом ключе, но увеличивают размер индекса, но доступны при Index Only Scan.

---

## Partial Index

Индексирует только часть строк — меньше размер, быстрее обновление:

```sql
-- 99% заказов — completed, индексируем только pending
CREATE INDEX idx_orders_pending ON orders (user_id, created_at)
WHERE status = 'pending';

-- Sparse data: индексируем только ненулевые значения
CREATE INDEX idx_promo ON orders (promo_code)
WHERE promo_code IS NOT NULL;
```

Partial index используется только если `WHERE` запроса совместим с условием индекса. Planner должен знать, что условие выполнено — иногда нужно передавать константу явно.

---

## HOT Update и Write Amplification

**Проблема Write Amplification:** при `UPDATE` PostgreSQL должен обновить **все** индексы таблицы, не только по изменённым столбцам. Таблица с 10 индексами = 10 дополнительных операций записи.

**HOT (Heap Only Tuple) Update** — оптимизация: если `UPDATE` не меняет индексированные столбцы И новая версия строки помещается на ту же страницу, PostgreSQL создаёт linked chain внутри страницы без обновления индексов.

```
HOT:     heap → heap (no index update)  — быстро
Non-HOT: heap + index1 + ... + index10  — дорого
```

**Как помочь HOT** — оставить место на странице через `fillfactor`:

```sql
-- 30% каждой страницы резервируется для HOT-updates
ALTER TABLE orders SET (fillfactor = 70);

-- Применится при следующем VACUUM FULL или CLUSTER
```

---

## Функциональные индексы

```sql
-- Поиск без учёта регистра
CREATE INDEX idx_users_email ON users (LOWER(email));
SELECT * FROM users WHERE LOWER(email) = LOWER('User@Example.com');
-- ⚠️ WHERE email = 'user@example.com' — индекс НЕ использует!
-- Запрос должен точно совпадать с функцией в индексе

-- По части строки (год из даты)
CREATE INDEX idx_orders_year ON orders (EXTRACT(YEAR FROM created_at));
SELECT * FROM orders WHERE EXTRACT(YEAR FROM created_at) = 2024;

-- По выражению над JSONB
CREATE INDEX idx_meta_color ON products ((metadata->>'color'));
SELECT * FROM products WHERE metadata->>'color' = 'red';
```

---

## Проверка индекса на конкретном запросе

Для истории заказов пользователя нужны `WHERE user_id = ... ORDER BY created_at DESC LIMIT 20`. Индекс с ведущим user_id и последующим created_at может одновременно ограничить поиск и дать порядок. Индекс только по status решает другую задачу. Сравни план, возвращённые строки, Heap Fetches и BUFFERS до/после на характерных параметрах; затем оцени цену дополнительных записей и размер индекса.

`idx_scan = 0` — повод проверить период наблюдения и назначение индекса, а не автоматически удалить его: индекс может обеспечивать ограничение или редкую критичную операцию.

## Подводные камни

**Низкая кардинальность не делает индекс автоматически бесполезным.** Важны доля выбранных строк, перекос распределения и остальные условия. Partial или composite index могут помочь конкретному запросу; решение проверяют планом.

**Функция вокруг столбца отключает индекс:**
```sql
-- Индекс на created_at — но вот так индекс НЕ используется:
WHERE DATE(created_at) = '2024-01-15'   -- функция вокруг столбца!
-- Правильно:
WHERE created_at >= '2024-01-15' AND created_at < '2024-01-16'
```

**Слишком много индексов** = медленные INSERT/UPDATE/DELETE + bloat. Аудитуй использование:
```sql
SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read, idx_tup_fetch
FROM pg_stat_user_indexes
WHERE idx_scan = 0  -- индексы которые никто не использует
ORDER BY pg_relation_size(indexrelid) DESC;
```

**Неявное приведение типов отключает индекс:**
```sql
-- Индекс на integer user_id
-- An unknown string literal can be inferred as integer; it does not inherently disable the index.
SELECT * FROM orders WHERE user_id = '12345';
-- Applying a cast to the column changes the indexed expression.
SELECT * FROM orders WHERE user_id::text = '12345';
```

---

## См. также

- [09-query-optimization.md](09-query-optimization.md) — EXPLAIN для проверки используемых индексов и типов сканирований
- [05-join-algorithms.md](05-join-algorithms.md) — как индексы влияют на выбор алгоритма JOIN

---

← [Pessimistic и Optimistic Locking](03-locking.md) · [Оглавление раздела](README.md) · [JOIN: типы и алгоритмы PostgreSQL](05-join-algorithms.md) →

[Главная](../../README.md) → [Backend](../README.md) → [Кеширование](README.md) → Стратегии кеширования

# Стратегии кеширования

> Cache-aside, read-through, write-through, write-behind и refresh-ahead.

## Содержание

- [Порядок работы cache-aside](#порядок-работы-cache-aside)
- [Стратегии](#стратегии)
- [Псевдокод cache-aside и контракт отказа](#псевдокод-cache-aside-и-контракт-отказа)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)
- [Реализация](#реализация)

## Порядок работы cache-aside

Чтение сначала проверяет кеш. При промахе приложение читает источник, записывает значение с TTL и возвращает его. Изменение сначала фиксируется в основном хранилище, затем инициирует инвалидацию. Это не делает два хранилища атомарными: гонки и сбои требуют отдельного анализа консистентности.

## Стратегии

### Cache-Aside (Lazy Loading)

Приложение само управляет кешем: сначала ищет в кеше, при miss — идёт в БД и кладёт результат в кеш.

```mermaid
sequenceDiagram
    participant App
    participant Cache
    participant DB

    App->>Cache: GET product:42
    Cache-->>App: MISS (null)
    App->>DB: SELECT * FROM products WHERE id=42
    DB-->>App: Product data
    App->>Cache: SET product:42 → data (TTL=5m)
    App-->>App: return data

    Note over App,Cache: Next request:
    App->>Cache: GET product:42
    Cache-->>App: HIT → return data (no DB call)
```

**Плюсы:** простота, кешируется только то, что реально запрашивается.
**Минусы:** промах включает стоимость загрузки из источника, риск stampede при одновременных miss.

### Read-Through

Кеш сам обращается к БД при miss. Приложение всегда читает только из кеша.

```mermaid
sequenceDiagram
    participant App
    participant Cache
    participant DB

    App->>Cache: GET product:42
    Cache->>Cache: MISS
    Cache->>DB: SELECT product (внутри кеша)
    DB-->>Cache: Product data
    Cache->>Cache: SET product:42
    Cache-->>App: return data
```

**Плюсы:** логика кеширования скрыта от приложения.
**Минусы:** сложнее настроить, кеш должен знать о схеме данных.

### Write-Through

Операция ждёт синхронного пути записи в источник и обновления кеша; это не обязательно общая атомарная транзакция.

```mermaid
sequenceDiagram
    participant App
    participant Cache
    participant DB

    App->>Cache: SET product:42 = newData
    Cache->>DB: UPDATE products (синхронно)
    DB-->>Cache: OK
    Cache-->>App: OK
```

**Плюсы:** после успешной синхронной записи кеш содержит новое значение. Частичный сбой и конкурентные записи всё равно требуют обработки.
**Минусы:** write latency выше (два хранилища), при редких чтениях записываем в кеш зря.

### Write-Behind (Write-Back)

Запись сначала в кеш, потом асинхронно в БД. Приложение получает быстрое подтверждение.

```mermaid
graph LR
    App -->|"1. fast write"| Cache[(Cache)]
    Cache -->|"2. async, batched"| DB[(Database)]
```

**Плюсы:** минимальный write latency, batching для БД.
**Минусы:** риск потери данных (кеш упал до записи в БД), сложность реализации, не подходит для финансовых данных.

### Refresh-Ahead (Prefetching)

Кеш предсказывает, что данные скоро понадобятся, и обновляет их до истечения TTL.

```
TTL=10 мин, refresh threshold=80%
→ После 8 минут → фоновое обновление кеша
→ Вероятность miss уменьшается, если фоновое обновление успело завершиться
```

**Плюсы:** уменьшает вероятность miss, если refresh своевременен; актуальность зависит от источника и протокола обновления.
**Минусы:** сложность определения "популярных" ключей, лишние обращения к БД.

### Сравнение стратегий

| Стратегия | Read Latency | Write Latency | Актуальность | Сложность |
|-----------|-------------|--------------|-------------|----------|
| Cache-Aside | Высокий на miss | Стандартный | Через TTL | Низкая |
| Read-Through | Высокий на miss | Стандартный | Через TTL | Средняя |
| Write-Through | Низкий | Высокий | После успешной записи | Средняя |
| Write-Behind | Низкий | Минимальный | Задержка | Высокая |
| Refresh-Ahead | Низкий при успешном refresh | Зависит от реализации | Зависит от обновления | Высокая |

В [примере .NET](../../languages/csharp-dotnet/caching/02-cache-strategies.md) БД и кеш обновляются последовательно, без общей транзакции. Если запись в кеш упадёт после commit БД, значения разойдутся. Это упрощённая иллюстрация, а не гарантия согласованности.

## Псевдокод cache-aside и контракт отказа

```text
read(key):
  if a valid cached value exists: return it
  sourceValue = load from the authoritative store
  cache sourceValue with a bounded lifetime
  return sourceValue
```

Это псевдокод, не полная конкурентная реализация. Между miss и заполнением другой запрос может изменить источник. Отдельно решаются coalescing, negative caching, ключи авторизации и отказ записи в кеш.

Если кеш недоступен, допустим ли обход к БД? Для некритичного каталога можно продолжить с ограничением конкурентных загрузок. Для механизма, где Redis хранит единственное подтверждение принятой записи, потеря Redis уже имеет другой смысл: это не просто необязательная оптимизация. Выбор cache-aside не задаёт универсальную политику ошибок. [Реализации .NET](../../languages/csharp-dotnet/caching/02-cache-strategies.md#стратегии).

## Подводные камни

Синхронные две записи не создают общей транзакции. Выбери допустимое устаревание и поведение при частичном сбое.

## См. также

- [Инвалидация и консистентность](06-invalidation-consistency.md)
- [Stampede, penetration, avalanche и hot key](07-cache-problems.md)
- [Оглавление раздела](README.md)

## Реализация

[Примеры на C#/.NET](../../languages/csharp-dotnet/caching/02-cache-strategies.md).

---

← [Уровни кеширования](01-cache-levels.md) · [Оглавление раздела](README.md) · [TTL и вытеснение](03-expiration-eviction.md) →

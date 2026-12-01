[Главная](../../../README.md) → [C#/.NET](../README.md) → [Кеширование в C#/.NET](README.md) → Инвалидация и консистентность: практика C#/.NET

# Инвалидация и консистентность: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../backend/caching/06-invalidation-consistency.md).

[Общая теория](../../../backend/caching/06-invalidation-consistency.md) · [Раздел](README.md)

Существующие учебные фрагменты используют IMemoryCache/IDistributedCache и, где показано, StackExchange.Redis. Типы приложения и patch-manifest опущены; фрагменты не являются готовой системой согласованного кеширования.

## Содержание

- [Stale data и инвалидация](#stale-data-и-инвалидация)

## Stale data и инвалидация

**Последовательное изменение БД и кеша — учебное упрощение:**

```csharp
public async Task UpdateProductAsync(Product product, CancellationToken ct)
{
    _db.Update(product);
    await _db.SaveChangesAsync(ct);

    // Инвалидируем кеш сразу после изменения
    await _cache.RemoveAsync($"product:{product.Id}", ct);

    // Можно сразу прогреть
    await _cache.SetStringAsync($"product:{product.Id}",
        JsonSerializer.Serialize(product),
        new DistributedCacheEntryOptions { AbsoluteExpirationRelativeToNow = TimeSpan.FromMinutes(30) },
        ct);
}
```

**Инвалидация через Pub/Sub** (для нескольких инстансов):

```csharp
// Publisher (при изменении данных)
await _redis.GetSubscriber().PublishAsync("cache-invalidation", $"product:{id}");

// Subscriber (в каждом инстансе приложения)
await _redis.GetSubscriber().SubscribeAsync("cache-invalidation", (channel, message) =>
{
    _memoryCache.Remove(message.ToString());
});
```

### Гонка читателя и писателя

1. Читатель получает старое значение из БД, но ещё не записал его в кеш.
2. Писатель сохраняет новое значение и удаляет кеш.
3. Читатель записывает старое значение уже после удаления.

TTL ограничивает срок конкретной копии; повторное заполнение старым значением может начать его заново, поэтому гонка остаётся. Для более строгих требований нужны версии записей, согласованный порядок операций или проверка версии перед заполнением. Сбой после commit БД и до invalidation обрабатывают повторной доставкой события, например через Outbox.

Pub/Sub не сохраняет события: отключившийся процесс может пропустить invalidation. У L1 должен быть конечный TTL и стратегия восстановления. Быстрое повторное заполнение в примере также может конкурировать с другой записью; оно не даёт строгой консистентности.

---

← [Кеширование в .NET](05-dotnet-cache.md) · [Оглавление раздела](README.md) · [Stampede, penetration, avalanche и hot key: практика C#/.NET](07-cache-problems.md) →

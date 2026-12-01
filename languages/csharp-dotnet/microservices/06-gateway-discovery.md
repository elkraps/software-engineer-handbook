[Главная](../../../README.md) → [C#/.NET](../README.md) → [Микросервисы](README.md) → Service Discovery и API Gateway: практика C#/.NET

# Service Discovery и API Gateway: практика C#/.NET

> Настрой маршрут reverse proxy явно и проверь путь, который реально получает backend.

[Общая теория](../../../architecture/microservices/06-gateway-discovery.md).

## Содержание

- [API Gateway](#api-gateway)
- [Service Mesh](#service-mesh)
- [См. также](#см-также)

## API Gateway

Контекст: ASP.NET Core 8 и `Yarp.ReverseProxy` 2.3.0. Официальная документация YARP подтверждает поддержку .NET 8 для этой версии. Два блока относятся к одному приложению: Program.cs и appsettings.json.

```csharp
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddReverseProxy()
    .LoadFromConfig(builder.Configuration.GetSection("ReverseProxy"));
var app = builder.Build();
app.MapReverseProxy();
app.Run();
```

```json
{
  "ReverseProxy": {
    "Routes": {
      "orders": {
        "ClusterId": "orders",
        "Match": { "Path": "/api/orders/{**catch-all}" },
        "Transforms": [{ "PathRemovePrefix": "/api" }]
      }
    },
    "Clusters": {
      "orders": {
        "Destinations": {
          "service": { "Address": "http://orders.shop.svc.cluster.local/" }
        }
      }
    }
  }
}
```

Запрос `/api/orders/o-42` поступает backend как `/orders/o-42`. В этом примере DNS указывает на Service в namespace shop, порт Service — 80. Это отличается от containerPort 8080, который указан в Service targetPort.

В учебном внутрикластерном маршруте выбран HTTP. Это не правило «после gateway всегда HTTP». Внешний HTTPS, TLS к backend, auth, авторизация, rate limiting и health policy здесь не настроены. YARP не превращает конфигурацию маршрута в готовую защищённую платформу.

Для проверки сначала запроси backend напрямую, затем через proxy; сравни путь, статус и заголовки. При 404 проверь преобразование пути, при ошибке соединения — DNS/порт/Service endpoints.

## Service Mesh

Mesh устанавливается на уровне инфраструктуры; универсального NuGet-пакета, который заменяет его настройку, нет. Приложение продолжает использовать согласованные адреса, переносить trace context и различать бизнес-результат от ошибки сети.

Для исходящего HttpClient с подходящей instrumentation контекст может передаваться автоматически. Для собственного транспорта сообщений нужно проверить поддержку inject/extract; наличие sidecar этого не гарантирует. [Activity и границы instrumentation](07-observability.md#distributed-tracing).

Согласуй retry mesh с [Polly](04-reliability-polly.md): два уровня повторов меняют число обращений и общий бюджет. mTLS между proxy не заменяет разрешение на чтение конкретного заказа в приложении.

## См. также

- [Общий путь запроса](../../../architecture/microservices/06-gateway-discovery.md#api-gateway).
- [Deployment](08-deployment.md) — порты и readiness.

---

← [Saga и Outbox: практика C#/.NET](05-saga-outbox.md) · [Оглавление раздела](README.md) · [Observability: практика C#/.NET](07-observability.md) →

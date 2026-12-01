[Главная](../../../README.md) → [C#/.NET](../README.md) → [Микросервисы](README.md) → Deployment: практика C#/.NET

# Deployment: практика C#/.NET

> Свяжи .NET-образ, порт приложения и проверки готовности с нейтральной схемой развёртывания.

[Общая теория](../../../architecture/microservices/08-deployment.md).

## Содержание

- [Docker](#docker)
- [Kubernetes — ключевые объекты](#kubernetes--ключевые-объекты)
- [Feature Flags](#feature-flags)

## Docker

Контекст: ASP.NET Core 8, framework-dependent публикация; один `OrderService.csproj` находится рядом с Dockerfile, имя сборки — OrderService. Это учебная база .NET 8 из исходного материала, не рекомендация выбирать её для любого нового проекта. Перед реальным выпуском проверяют актуальную поддержку и патчи.

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build
WORKDIR /src
COPY OrderService.csproj ./
RUN dotnet restore OrderService.csproj
COPY . ./
RUN dotnet publish OrderService.csproj -c Release -o /out --no-restore /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS runtime
WORKDIR /app
ENV ASPNETCORE_HTTP_PORTS=8080
USER app
COPY --from=build /out/ ./
EXPOSE 8080
ENTRYPOINT ["dotnet", "OrderService.dll"]
```

В стандартном Linux-образе .NET 8 доступен непривилегированный пользователь app. Приложение должно иметь права только на необходимые writable-пути; пример ничего не пишет в /app. В .dockerignore исключаются bin, obj, .git и локальные секреты. Для нескольких проектов меняются COPY/restore и контекст сборки — `COPY .. .` не решает доступ к файлам вне build context.

SDK остаётся в build-стадии. Тег 8.0 изменяемый; для фиксированного выпуска выбирают проверенный digest/артефакт и управляют обновлениями отдельно. Docker build и запуск этого сервиса требуют реального проекта; в данном разделе такого проекта нет.

## Kubernetes — ключевые объекты

Общие Deployment, Service, probes и rolling-параметры находятся [в общей главе](../../../architecture/microservices/08-deployment.md#kubernetes--ключевые-объекты), без дублирования YAML здесь.

Для показанного образа согласуются четыре значения: приложение слушает 8080, containerPort — 8080, Service targetPort ведёт к этому порту, probes обращаются туда же. Service port может быть 80. EXPOSE — метаданные образа, не команда запуска слушателя и не публикация порта наружу.

[Health endpoints](07-observability.md#health-checks) должны быть действительно зарегистрированы. Настройка connection string поступает во время запуска; пример переменной окружения — `ConnectionStrings__Orders`, значение приходит из настроенного хранилища секретов. Пароль в Dockerfile или публичном YAML не нужен.

## Feature Flags

Для простого статического переключателя достаточно IConfiguration из ASP.NET Core:

```json
{"Features":{"NewCheckout":false}}
```

```csharp
var enabled = configuration.GetValue<bool>("Features:NewCheckout");
return enabled
    ? await NewCheckoutAsync(ct)
    : await LegacyCheckoutAsync(ct);
```

Обе ветки — код приложения, опущенный из примера. Значение выбирается один раз на операцию. Это простой boolean-флаг: он не реализует процентные группы, таргетинг и гарантированное динамическое обновление конфигурации во всех репликах. Для таких требований нужно отдельно выбрать и проверить feature-management механизм.

После включения проверь обе ветки, состояние уже начатых процессов и возможность отключения без повреждения данных. Флаг не отменяет уже выполненные платежи и не заменяет совместимые миграции.

---

← [Observability: практика C#/.NET](07-observability.md) · [Оглавление раздела](README.md) · [GRASP в микросервисах и антипаттерны: практика C#/.NET](09-antipatterns.md) →

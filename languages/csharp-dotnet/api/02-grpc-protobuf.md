[Главная](../../../README.md) → [C#/.NET](../README.md) → [API и протоколы в C#/.NET](README.md) → gRPC: Protocol Buffers: практика C#/.NET

# gRPC: Protocol Buffers: практика C#/.NET

> Примеры и ограничения выбранного подхода; общая теория и реализации связаны точечными ссылками.

[Общая теория](../../../backend/api-design/03-grpc-protobuf.md).

[Общая теория](../../../backend/api-design/03-grpc-protobuf.md) · [Раздел](README.md)

Примеры реализации и особенности платформы. Фрагменты иллюстрируют механизмы; используемые версии и ограничения сохранены из исходных материалов.

## Содержание

- [Синтаксис .proto файла](#синтаксис-proto-файла)
- [Well-known Types](#well-known-types)
- [См. также](#см-также)

## Синтаксис .proto файла

```protobuf
syntax = "proto3";               // обязательно первой строкой
option csharp_namespace = "OrderService.Grpc";  // namespace в генерированном коде
package orders;                  // пространство имён для избежания конфликтов

import "google/protobuf/timestamp.proto";  // well-known types

// Определение сервиса
service OrderService {
    rpc GetOrder    (GetOrderRequest)   returns (OrderResponse);           // unary
    rpc ListOrders  (ListOrdersRequest) returns (stream OrderResponse);    // server streaming
    rpc BatchCreate (stream CreateOrderRequest) returns (BatchResult);     // client streaming
    rpc WatchOrders (stream WatchRequest) returns (stream OrderResponse);  // bidi streaming
}

// Сообщения
message GetOrderRequest {
    int64 id = 1;
}

message CreateOrderRequest {
    int64 customer_id = 1;
    repeated OrderItem items = 2;  // repeated = массив
    optional string notes = 3;     // proto3: явная опциональность (hasField)
}

message OrderItem {
    int64 product_id = 1;
    int32 quantity   = 2;
    double price     = 3;
}

message OrderResponse {
    int64                    id          = 1;
    int64                    customer_id = 2;
    OrderStatus              status      = 3;
    repeated OrderItem       items       = 4;
    google.protobuf.Timestamp created_at = 5;  // well-known type
    map<string, string>      metadata   = 6;  // map type
}

message BatchResult {
    int32 created = 1;
    int32 failed  = 2;
}

message ListOrdersRequest {
    int64  customer_id = 1;
    int32  page_size   = 2;
    string page_token  = 3;
}

message WatchRequest {
    repeated int64 order_ids = 1;
}

// Enum — первое значение всегда 0 (UNSPECIFIED)
enum OrderStatus {
    ORDER_STATUS_UNSPECIFIED = 0;  // дефолт при десериализации неизвестного значения
    ORDER_STATUS_PENDING     = 1;
    ORDER_STATUS_CONFIRMED   = 2;
    ORDER_STATUS_SHIPPED     = 3;
    ORDER_STATUS_CANCELLED   = 4;
}
```

**Генерация C# кода из .proto:**

```xml
<!-- OrderService.csproj -->
<ItemGroup>
    <PackageReference Include="Grpc.AspNetCore" Version="2.62.0" />
    <PackageReference Include="Google.Protobuf" Version="3.27.0" />
    <PackageReference Include="Grpc.Tools" Version="2.62.0" PrivateAssets="All" />
</ItemGroup>

<ItemGroup>
    <!-- GrpcServices=Server — генерирует серверный базовый класс -->
    <Protobuf Include="Protos\orders.proto" GrpcServices="Server" />
    <!-- GrpcServices=Client — генерирует клиентский stub -->
    <!-- GrpcServices=Both   — для библиотек, используемых как сервером так и клиентом -->
</ItemGroup>
```

`Grpc.Tools` запускает `protoc` при сборке и генерирует C# файлы в `obj/` директории.

---

## Well-known Types

Google предоставляет стандартные типы для часто встречающихся данных:

```protobuf
import "google/protobuf/timestamp.proto";
import "google/protobuf/duration.proto";
import "google/protobuf/wrappers.proto";
import "google/protobuf/any.proto";
import "google/protobuf/struct.proto";

message Event {
    google.protobuf.Timestamp occurred_at = 1;  // UTC timestamp
    google.protobuf.Duration  duration    = 2;  // timespan

    // Nullable типы (обёртки над примитивами)
    google.protobuf.Int32Value optional_count = 3;  // null если не задан
    google.protobuf.StringValue optional_note = 4;

    // Произвольный тип с type URL
    google.protobuf.Any payload = 5;

    // Динамическая структура (как JSON object)
    google.protobuf.Struct metadata = 6;
}
```

```csharp
// Timestamp ↔ DateTime
var ts = Timestamp.FromDateTime(DateTime.UtcNow);
DateTime dt = ts.ToDateTime();

// Nullable int через wrapper
var msg = new Event { OptionalCount = 42 };          // задан
var empty = new Event { OptionalCount = null };       // не задан (HasValue = false)

// Any — упаковка произвольного сообщения
var any = Any.Pack(new OrderResponse { Id = 42 });
if (any.Is(OrderResponse.Descriptor))
{
    var order = any.Unpack<OrderResponse>();
}
```

---

## См. также

- [03-grpc-dotnet.md](03-grpc-dotnet.md) — реализация gRPC сервера и клиента в .NET
- [07-comparison.md](07-comparison.md) — когда protobuf/gRPC vs REST/JSON

---

← [REST: версионирование, пагинация, ошибки: практика C#/.NET](01-rest-patterns.md) · [Оглавление раздела](README.md) · [gRPC в .NET: стриминг, Interceptors, gRPC-Web](03-grpc-dotnet.md) →

[Главная](../../README.md) → [Backend](../README.md) → [API и протоколы](README.md) → SOAP: сообщения, контракты и ошибки

# SOAP: сообщения, контракты и ошибки

> SOAP задаёт XML-модель сообщений и их обработки; WSDL описывает контракт сервиса, а HTTP и WS-Security отвечают за другие части взаимодействия.

## Содержание

- [SOAP, XML, WSDL и HTTP — разные уровни](#soap-xml-wsdl-и-http--разные-уровни)
- [Envelope, Header, Body и namespaces](#envelope-header-body-и-namespaces)
- [mustUnderstand и посредники](#mustunderstand-и-посредники)
- [SOAP 1.1 и 1.2 на проводе](#soap-11-и-12-на-проводе)
- [Полный обмен SOAP 1.1 поверх HTTP](#полный-обмен-soap-11-поверх-http)
- [Fault и транспортная ошибка](#fault-и-транспортная-ошибка)
- [Как читать WSDL и XSD](#как-читать-wsdl-и-xsd)
- [Document/literal, RPC и совместимость](#documentliteral-rpc-и-совместимость)
- [HTTPS и WS-Security](#https-и-ws-security)
- [Timeout, повтор и неизвестный результат](#timeout-повтор-и-неизвестный-результат)
- [Когда выбирать SOAP и чем он отличается от REST](#когда-выбирать-soap-и-чем-он-отличается-от-rest)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## SOAP, XML, WSDL и HTTP — разные уровни

SOAP — протокол обмена структурированными сообщениями. XML определяет представление, SOAP — Envelope, правила обработки заголовков и Fault, WSDL — описание операций и bindings. HTTP является распространённым транспортом, но SOAP не сводится к одному HTTP POST.

Наличие XML в HTTP body ещё не делает API SOAP. У SOAP есть собственные namespaces и модель обработки. В свою очередь, WSDL не отправляется с каждым запросом и не проверяет бизнес-правила: по нему инструменты могут сгенерировать типы и proxy.

Для примеров выбран запрос `GetOrder(OrderId)` в namespace `urn:handbook:orders:v1`. Это document/literal SOAP 1.1 поверх HTTPS, одна операция чтения и объявленный Fault. Адрес `orders.example.com` учебный, живой сервис не предоставляется. [SOAP 1.1](https://www.w3.org/TR/2000/NOTE-SOAP-20000508/) и [SOAP 1.2](https://www.w3.org/TR/soap12-part1/) — разные wire-контракты.

## Envelope, Header, Body и namespaces

```xml
<?xml version="1.0" encoding="utf-8"?>
<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"
            xmlns:o="urn:handbook:orders:v1">
  <s:Header>
    <o:CorrelationId>s-42</o:CorrelationId>
  </s:Header>
  <s:Body>
    <o:GetOrder>
      <o:OrderId>o-42</o:OrderId>
    </o:GetOrder>
  </s:Body>
</s:Envelope>
```

Envelope обязателен, Header необязателен, Body обязателен; Header, если есть, располагается перед Body. Прикладные header blocks содержат метаданные по контракту. Header в примере демонстрирует место корреляции: минимальный WSDL практической главы этот дополнительный header не объявляет и не требует.

Идентичность XML-элемента определяется namespace URI и local name, а не буквами префикса. `s:Envelope` и `env:Envelope` эквивалентны при одинаковом URI; `Envelope` без SOAP namespace — другой элемент. Внутри GetOrder схема определяет namespace дочерних полей, их порядок и типы. Наивный поиск по `LocalName == "Status"` может взять элемент из другого контракта.

Body несёт прикладной payload или SOAP Fault. Сам SOAP не требует ровно одного прикладного элемента в любом сообщении, но конкретный binding и профиль совместимости накладывают ограничения. Для нашего document/literal контракта wrapper GetOrder является одним элементом тела.

## mustUnderstand и посредники

Header block может быть адресован конкретной роли: в SOAP 1.1 используется `actor`, в 1.2 — `role`. Это позволяет SOAP-посредникам обрабатывать предназначенные им заголовки. Обычный HTTP reverse proxy не обязательно является таким SOAP-посредником.

Если block адресован текущему SOAP node и помечен `mustUnderstand`, node обязан понимать и корректно обработать его семантику либо вернуть Fault. Прочитать XML недостаточно. В SOAP 1.1 пример атрибута — `s:mustUnderstand="1"`. В SOAP 1.2 правила значений и модель ролей уточнены.

Необязательный неизвестный header может быть проигнорирован по правилам SOAP; обязательный не должен молча терять смысл. Поэтому нельзя превращать непонятный security header в «обычную метаинформацию» и продолжать обработку. Подробности ролей и mandatory headers описаны в [SOAP 1.2 Part 1](https://www.w3.org/TR/soap12-part1/#soapmuprot).

## SOAP 1.1 и 1.2 на проводе

| Свойство | SOAP 1.1 | SOAP 1.2 |
|---|---|---|
| Envelope namespace | `http://schemas.xmlsoap.org/soap/envelope/` | `http://www.w3.org/2003/05/soap-envelope` |
| Тип содержимого при HTTP binding | `text/xml` | `application/soap+xml` |
| Обозначение action | HTTP header `SOAPAction` по binding | Параметр `action` в media type, если используется |
| Fault | `faultcode`, `faultstring`, опциональные `faultactor`, `detail` | `Code`, `Reason`, опциональные `Node`, `Role`, `Detail`; возможен Subcode |
| Основные fault codes | `Client`, `Server`, `MustUnderstand`, `VersionMismatch` | `Sender`, `Receiver`, `MustUnderstand`, `VersionMismatch` и другие по спецификации |

Нельзя поменять только Content-Type и считать сообщение обновлённым до 1.2: отличаются namespace, Fault и правила binding. Параметр action SOAP 1.2 также не равен автоматически WS-Addressing Action: WS-Addressing является отдельным расширением, согласуемым сторонами.

SOAPAction не является URL, по которому клиент делает второй HTTP-запрос. В нашем контракте это строковый идентификатор операции. Сервер может учитывать одновременно action и QName тела. Несовпадение даёт protocol/dispatch error, даже если XML синтаксически корректен.

## Полный обмен SOAP 1.1 поверх HTTP

Ниже показаны HTTP-заголовки и XML; на реальном проводе HTTP использует CRLF и корректный framing. Content-Length намеренно не приведён: его рассчитывает HTTP-библиотека по фактическим байтам.

```http
POST /soap HTTP/1.1
Host: orders.example.com
Content-Type: text/xml; charset=utf-8
SOAPAction: "urn:handbook:orders:v1/GetOrder"

<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/">
  <s:Body>
    <GetOrder xmlns="urn:handbook:orders:v1">
      <OrderId>o-42</OrderId>
    </GetOrder>
  </s:Body>
</s:Envelope>
```

Успешный ответ по тому же контракту:

```http
HTTP/1.1 200 OK
Content-Type: text/xml; charset=utf-8

<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/">
  <s:Body>
    <GetOrderResponse xmlns="urn:handbook:orders:v1">
      <Status>Paid</Status>
      <AmountMinor>2400</AmountMinor>
      <Currency>RUB</Currency>
    </GetOrderResponse>
  </s:Body>
</s:Envelope>
```

GET /soap?wsdl — возможная конвенция публикации metadata конкретного сервера, не универсальное правило SOAP. Для вызова нужны endpoint, binding и операция из согласованного контракта, а не догадка по расширению URL.

## Fault и транспортная ошибка

Не найденный заказ в нашем учебном API представлен объявленным Fault:

```http
HTTP/1.1 500 Internal Server Error
Content-Type: text/xml; charset=utf-8

<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/">
  <s:Body>
    <s:Fault>
      <faultcode>s:Client</faultcode>
      <faultstring xml:lang="en">Order was not found</faultstring>
      <detail>
        <GetOrderFault xmlns="urn:handbook:orders:v1">
          <Code>OrderNotFound</Code>
        </GetOrderFault>
      </detail>
    </s:Fault>
  </s:Body>
</s:Envelope>
```

SOAP 1.1 HTTP binding использует HTTP 500 при SOAP processing error. Поэтому `500` может нести структурированный Fault, а не HTML stack trace и не обязательно временную ошибку инфраструктуры. Клиенту нужно различать status, media type и SOAP body. При этом proxy тоже может вернуть 500 с HTML — это уже не SOAP Fault.

`faultstring` предназначен для объяснения человеку; для программного решения используют code/detail по контракту. Внутренняя exception и стек сервера не должны становиться публичным detail. Fault не доказывает автоматически, что никаких эффектов до ошибки не было: это зависит от операции и момента отказа.

В SOAP 1.2 форма отличается:

```xml
<env:Envelope xmlns:env="http://www.w3.org/2003/05/soap-envelope">
  <env:Body>
    <env:Fault>
      <env:Code><env:Value>env:Sender</env:Value></env:Code>
      <env:Reason><env:Text xml:lang="en">Order was not found</env:Text></env:Reason>
      <env:Detail>
        <GetOrderFault xmlns="urn:handbook:orders:v1">
          <Code>OrderNotFound</Code>
        </GetOrderFault>
      </env:Detail>
    </env:Fault>
  </env:Body>
</env:Envelope>
```

HTTP mapping SOAP 1.2 задаёт разные статусы для разных fault conditions; нельзя переносить правило «все faults — 500» на любые bindings. Таблицы находятся в [SOAP 1.2 Part 2](https://www.w3.org/TR/soap12-part2/#soapinhttp).

## Как читать WSDL и XSD

Для WSDL 1.1 цепочка чтения такова:

```text
service / port -> endpoint address + binding
binding -> SOAP version, action, style, literal/encoded
portType / operation -> input, output, declared faults
message / part -> referenced elements or types
XSD -> payload structure, namespaces and value constraints
```

| Часть WSDL 1.1 | На какой вопрос отвечает |
|---|---|
| `types` | Какие XSD-типы и элементы используются? |
| `message` | Из каких parts состоит вход, выход или fault? |
| `portType` | Какие абстрактные операции доступны? |
| `binding` | Как конкретно сериализовать и передавать эти операции? |
| `service` / `port` | Какой адрес использует выбранный binding? |

XSD задаёт `sequence`, типы чисел/дат, cardinality (`minOccurs`, `maxOccurs`) и `nillable`. Отсутствующий элемент, пустая строка и `xsi:nil="true"` могут означать разные вещи. Namespace и порядок элементов могут быть wire-breaking даже при неизменном имени метода в C#.

WSDL 2.0 имеет другую модель и названия сущностей, например interface вместо portType. Не смешивайте пример WSDL 1.1 с документацией 2.0. Здесь используется [фиксированная спецификация WSDL 1.1](https://www.w3.org/TR/2001/NOTE-wsdl-20010315), а не изменяемая ссылка latest.

## Document/literal, RPC и совместимость

`document` описывает передачу XML-документа/элементов, `rpc` — структуру вызова с параметрами. `literal` означает соответствие описанной XML-схеме, `encoded` использует отдельные encoding rules. Это разные оси, а не четыре версии SOAP.

Наш WSDL использует document/literal с wrapper GetOrder и GetOrderResponse. Wrapper-конвенция удобна для proxy, но не отменяет XSD. Legacy RPC/encoded сервис может требовать возможностей, которые современный генератор не поддерживает. Наличие WSDL не гарантирует успешный импорт любым инструментом.

При подключении фиксируют metadata вместе со всеми импортируемыми XSD, версии генератора и пакетов. Проверяют хотя бы success, declared fault, optional/nil значения и фактический action. Регенерация proxy может изменить source API даже без очевидного переименования операции.

## HTTPS и WS-Security

HTTPS защищает транспортный участок между TLS peers. Если TLS завершается на gateway, следующий участок — отдельная граница; сообщение может быть доступно gateway в открытом виде.

[WS-Security](https://docs.oasis-open.org/wss-m/wss/v1.1.1/os/wss-SOAPMessageSecurity-v1.1.1-os.html) описывает security headers, tokens, подпись и шифрование частей SOAP-сообщения. При соответствующей конфигурации защита сообщения может сохраняться через посредников, завершающих TLS. Но наличие SOAP или Header не включает её автоматически.

| Механизм | Что защищает | Что нужно согласовать |
|---|---|---|
| TLS / HTTPS | Канал между транспортными peers | Trust chain, hostname, при необходимости client certificate |
| XML signature в WS-Security | Целостность и аутентичность подписанных частей | Какие элементы подписаны, ключи, algorithms, trust |
| XML encryption в WS-Security | Конфиденциальность зашифрованных частей | Получатель, ключи и algorithms |
| Timestamp / nonce и replay policy | Свежесть сообщения в рамках политики | Clock skew, срок, проверка уникальности и retention |

Подпись одного header не доказывает целостность неподписанного Body. Получатель должен обрабатывать именно те элементы, которые проверены подписью; XML signature wrapping — причина использовать проверенный security stack, а не самодельный поиск узлов по ID. UsernameToken не равен HTTP Basic Auth, а сам по себе не означает шифрование сообщения.

WS-Policy, WS-Addressing и WS-ReliableMessaging — отдельные спецификации. Даже подтверждение доставки не гарантирует единственный бизнес-эффект. Поддержку нужной комбинации проверяют у конкретных клиентского и серверного стеков. В практическом примере применяется только TLS, WS-Security не демонстрируется.

## Timeout, повтор и неизвестный результат

Рассмотрим изменяющую операцию CreateOrder: сервер зафиксировал заказ, но ответ потерялся. Timeout клиента не показывает, был ли commit. Повтор с новым ID способен создать второй заказ — SOAP Envelope эту проблему не решает.

Для безопасного восстановления контракт предусматривает стабильный OperationId, правила повторного вызова и поиск результата. CorrelationId для трассировки или WS-Addressing MessageID нельзя автоматически считать ключом бизнес-дедупликации.

Для GetOrder повтор обычно допустим по смыслу чтения, но всё равно ограничен общим бюджетом времени и нагрузкой. Повторять все Faults нельзя: неверная схема, MustUnderstand или OrderNotFound обычно требуют другого действия, а не быстрого requeue. Потеря соединения и HTTP 503 также требуют классификации, а не бесконечного retry.

## Когда выбирать SOAP и чем он отличается от REST

| Вопрос | SOAP | REST-подход к HTTP API |
|---|---|---|
| Базовая модель | Обмен сообщениями по протоколу | Ресурсы и ограничения архитектурного стиля |
| Описание контракта | Часто WSDL/XSD | Часто OpenAPI, но зависит от API |
| Ошибка | SOAP Fault + правила binding | HTTP semantics и согласованный формат ошибок |
| Содержимое | XML Envelope | Формат представления выбирается по контракту |
| Кеширование HTTP | POST-обмен не даёт обычной GET-модели автоматически | Может использовать GET, validators и Cache-Control |
| Message-level security | Стандарты WS-* при поддержке стеков | Требуется отдельно выбранный механизм |

SOAP оправдан при интеграции с существующим контрактом партнёра или требовании совместимых WS-* возможностей. Для нового простого API нужно оценить стоимость инструментов, XML-схем и сопровождения, а не выбирать по возрасту названия. Строгие контракты и HTTPS доступны и другим подходам; SOAP не является автоматически «надёжнее REST».

## Подводные камни

- Перепутать namespace SOAP 1.1/1.2 или прикладного payload.
- Вызывать операцию с action от другого binding.
- Выполнять EnsureSuccessStatusCode до анализа SOAP Fault в низкоуровневом HTTP-клиенте.
- Считать генерацию proxy интеграционным тестом сервиса.
- Разрешать DTD/external entity resolution и не ограничивать размер XML.
- Логировать полный security header, токены и персональные данные из Body.

## См. также

- [SOAP: практика C#/.NET](../../languages/csharp-dotnet/api/08-soap.md).
- [REST: семантика и ограничения](01-rest-design.md).
- [Сравнение протоколов](06-comparison.md).
- [TLS и проверка сертификатов](../networking/04-tls.md).
- [Saga: неизвестный результат операции](../../architecture/microservices/12-saga.md).

---

← [Сравнение протоколов](06-comparison.md) · [Оглавление раздела](README.md)

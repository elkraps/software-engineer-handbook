[Главная](../../../README.md) → [C#/.NET](../README.md) → [API и протоколы в C#/.NET](README.md) → SOAP: практика C#/.NET

# SOAP: практика C#/.NET

> Генерируем proxy из локального WSDL, явно задаём binding и проверяем XML-контракт и жизненный цикл клиента без запуска сервера.

## Содержание

- [Контекст и зависимости](#контекст-и-зависимости)
- [Подготовка проекта и генератора](#подготовка-проекта-и-генератора)
- [Полный локальный WSDL](#полный-локальный-wsdl)
- [Program.cs: явный режим вызова и очистка клиента](#programcs-явный-режим-вызова-и-очистка-клиента)
- [Почему Fault ловится до CommunicationException](#почему-fault-ловится-до-communicationexception)
- [OfflineChecks.cs: проверки без HTTP-сервера](#offlinecheckscs-проверки-без-http-сервера)
- [Как вызвать свой совместимый сервис](#как-вызвать-свой-совместимый-сервис)
- [Диагностика и повтор вызова](#диагностика-и-повтор-вызова)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Контекст и зависимости

C# 12 / .NET 8; `dotnet-svcutil` 8.0.0 и `System.ServiceModel.Http` 8.1.2. Это зафиксированные версии проверенного примера, а не требование использовать их для любой интеграции. [Теория SOAP](../../../backend/api-design/07-soap.md).

WCF Client обеспечивает клиентский SOAP stack. Он не является сервером WCF для ASP.NET Core; серверные реализации и их совместимость выбираются отдельно. Для этого упражнения сервер не нужен: запуск без аргументов выполняет только offline-проверки. Вызов реального endpoint доступен отдельным явным режимом `--call`.

Выбран document/literal SOAP 1.1 поверх HTTPS без WS-Addressing и WS-Security. Операция GetOrder возвращает учебный оплаченный заказ в RUB либо GetOrderFault с Code. Credentials и авторизация конкретного партнёра в контракт не включены.

## Подготовка проекта и генератора

```bash
dotnet new console --framework net8.0 -n SoapLab
cd SoapLab
dotnet new tool-manifest
dotnet tool install --local dotnet-svcutil --version 8.0.0
dotnet add package System.ServiceModel.Http --version 8.1.2
```

Сохраните следующий XML как `Orders.wsdl` в каталоге проекта. WSDL самодостаточен; imports из сети ему не нужны. Адрес `orders.example.com` — учебный placeholder, не доступный сервис.

## Полный локальный WSDL

```xml
<?xml version="1.0" encoding="utf-8"?>
<wsdl:definitions name="Orders"
    targetNamespace="urn:handbook:orders:v1"
    xmlns:tns="urn:handbook:orders:v1"
    xmlns:wsdl="http://schemas.xmlsoap.org/wsdl/"
    xmlns:soap="http://schemas.xmlsoap.org/wsdl/soap/"
    xmlns:xs="http://www.w3.org/2001/XMLSchema">
  <wsdl:types>
    <xs:schema targetNamespace="urn:handbook:orders:v1" elementFormDefault="qualified">
      <xs:element name="GetOrder">
        <xs:complexType><xs:sequence>
          <xs:element name="OrderId" type="xs:string" />
        </xs:sequence></xs:complexType>
      </xs:element>
      <xs:element name="GetOrderResponse">
        <xs:complexType><xs:sequence>
          <xs:element name="Status" type="xs:string" />
          <xs:element name="AmountMinor" type="xs:long" />
          <xs:element name="Currency" type="xs:string" />
        </xs:sequence></xs:complexType>
      </xs:element>
      <xs:element name="GetOrderFault">
        <xs:complexType><xs:sequence>
          <xs:element name="Code" type="xs:string" />
        </xs:sequence></xs:complexType>
      </xs:element>
    </xs:schema>
  </wsdl:types>
  <wsdl:message name="GetOrderInput">
    <wsdl:part name="parameters" element="tns:GetOrder" />
  </wsdl:message>
  <wsdl:message name="GetOrderOutput">
    <wsdl:part name="parameters" element="tns:GetOrderResponse" />
  </wsdl:message>
  <wsdl:message name="GetOrderError">
    <wsdl:part name="detail" element="tns:GetOrderFault" />
  </wsdl:message>
  <wsdl:portType name="OrdersPortType">
    <wsdl:operation name="GetOrder">
      <wsdl:input message="tns:GetOrderInput" />
      <wsdl:output message="tns:GetOrderOutput" />
      <wsdl:fault name="GetOrderFault" message="tns:GetOrderError" />
    </wsdl:operation>
  </wsdl:portType>
  <wsdl:binding name="OrdersSoap11" type="tns:OrdersPortType">
    <soap:binding style="document" transport="http://schemas.xmlsoap.org/soap/http" />
    <wsdl:operation name="GetOrder">
      <soap:operation soapAction="urn:handbook:orders:v1/GetOrder" />
      <wsdl:input><soap:body use="literal" /></wsdl:input>
      <wsdl:output><soap:body use="literal" /></wsdl:output>
      <wsdl:fault name="GetOrderFault"><soap:fault name="GetOrderFault" use="literal" /></wsdl:fault>
    </wsdl:operation>
  </wsdl:binding>
  <wsdl:service name="OrdersService">
    <wsdl:port name="OrdersSoap11Port" binding="tns:OrdersSoap11">
      <soap:address location="https://orders.example.com/soap" />
    </wsdl:port>
  </wsdl:service>
</wsdl:definitions>
```

Генерация из этого файла:

```bash
dotnet tool run dotnet-svcutil -- Orders.wsdl --namespace '*,OrdersReference' --outputDir ServiceReference --outputFile Reference.cs --serializer DataContractSerializer --noTypeReuse
```

Получается `ServiceReference/Reference.cs`, включающий OrdersPortTypeClient, GetOrderRequestBody, GetOrderResponseBody и GetOrderFault. Для этого WSDL удобный метод клиента — `GetOrderAsync(string OrderId)`, возвращающий GetOrderResponse с полем Body. Имена относятся именно к этому результату генерации; у другого WSDL они могут отличаться.

`--noTypeReuse` исключает автоматическое повторное использование типов из ссылок проекта, а serializer задан явно для воспроизводимости. В других XSD DataContractSerializer может не выразить нужный контракт: тогда оценивают XmlSerializer и проверяют wire-форму заново. Generated-код не редактируют вручную; настройку выносят в собственный код/partial classes.

[Microsoft: dotnet-svcutil](https://learn.microsoft.com/en-us/dotnet/core/additional-tools/dotnet-svcutil-guide) описывает импорт WSDL и обновление service reference. Перед повторной генерацией проверяют изменения metadata и generated API; приведённая команда предназначена для первоначальной генерации и не перезаписывает существующий Reference.cs.

## Program.cs: явный режим вызова и очистка клиента

Замените Program.cs следующим файлом. Для режима без аргументов также нужен OfflineChecks.cs из следующего раздела.

```csharp
using System.Runtime.Serialization;
using System.ServiceModel;
using System.ServiceModel.Channels;
using System.Text;
using System.Xml;
using System.Xml.Linq;
using OrdersReference;

if (args.Length == 0)
{
    await OfflineChecks.RunAsync();
    return;
}
if (args is not ["--call"])
    throw new ArgumentException("Usage: SoapLab [--call]");

var configuredUrl = Environment.GetEnvironmentVariable("SOAP_ENDPOINT")
    ?? throw new InvalidOperationException("SOAP_ENDPOINT is required");
if (!Uri.TryCreate(configuredUrl, UriKind.Absolute, out var endpoint) ||
    endpoint.Scheme != Uri.UriSchemeHttps)
    throw new InvalidOperationException("SOAP_ENDPOINT must be an absolute HTTPS URL");

var binding = new BasicHttpBinding(BasicHttpSecurityMode.Transport)
{
    OpenTimeout = TimeSpan.FromSeconds(3),
    SendTimeout = TimeSpan.FromSeconds(10),
    CloseTimeout = TimeSpan.FromSeconds(2),
    MaxReceivedMessageSize = 64 * 1024,
    MaxBufferSize = 64 * 1024,
    AllowCookies = false
};
binding.ReaderQuotas.MaxDepth = 32;
binding.ReaderQuotas.MaxStringContentLength = 16 * 1024;
binding.ReaderQuotas.MaxArrayLength = 16 * 1024;
var client = new OrdersPortTypeClient(binding, new EndpointAddress(endpoint));
try
{
    var response = await SoapCall.RunAsync(
        () => client.GetOrderAsync("o-42"),
        () => client.CloseAsync(),
        () => client.Abort(),
        warning => Console.Error.WriteLine(warning));
    var body = response.Body
        ?? throw new SerializationException("Response body is missing");
    if (body.AmountMinor < 0 || body.Status != "Paid" || body.Currency != "RUB")
        throw new SerializationException("Unexpected order response");
    Console.WriteLine($"Order status: {body.Status}; amount: {body.AmountMinor} {body.Currency}");
}
catch (FaultException<GetOrderFault> fault)
{
    Console.Error.WriteLine(fault.Detail?.Code == "OrderNotFound"
        ? "Order was not found."
        : "SOAP operation returned a declared fault.");
    Environment.ExitCode = 2;
}
catch (FaultException)
{
    Console.Error.WriteLine("SOAP operation returned an undeclared fault.");
    Environment.ExitCode = 3;
}
catch (TimeoutException)
{
    Console.Error.WriteLine("SOAP call timed out; no result was confirmed.");
    Environment.ExitCode = 4;
}
catch (CommunicationException)
{
    Console.Error.WriteLine("SOAP communication failed; no result was confirmed.");
    Environment.ExitCode = 5;
}

public static class SoapCall
{
    public static async Task<T> RunAsync<T>(Func<Task<T>> invoke,
        Func<Task> close, Action abort, Action<string> warn)
    {
        T response;
        try { response = await invoke(); }
        catch { abort(); throw; }

        try { await close(); }
        catch (Exception error) when (error is TimeoutException or CommunicationException)
        {
            abort();
            warn($"Response received; channel close failed: {error.GetType().Name}");
        }
        catch { abort(); throw; }
        return response;
    }
}
```

BasicHttpBinding здесь использует SOAP 1.1 и `Transport`, то есть HTTPS. Это не message-level security. Для другого SOAP binding нельзя просто заменить Content-Type в generated-клиенте: могут отличаться версия Envelope, addressing и security requirements. Точный binding берут из metadata и документации партнёра.

Quotas ограничивают размер сообщения и некоторые свойства XML. Они не заменяют бизнес-валидацию, лимит исходящей нагрузки и проверку всех требований реального контракта. Генератор этого примера создаёт default binding с очень большими лимитами, поэтому код намеренно передаёт собственный binding через конструктор.

SendTimeout у WCF client задаёт исходный operation timeout для request/reply, включая ожидание ответа; OpenTimeout и CloseTimeout относятся к соответствующим стадиям. Это не единый гарантированный дедлайн на весь workflow с очередями и retries. Generated GetOrderAsync не принимает CancellationToken; `WaitAsync(ct)` сам по себе прекратит ожидание, но не обязательно отменит запрос или серверное действие. В примере применяется ограничение операции binding, дополнительный cancellation-протокол не реализован.

Проверка ответа ожидает именно Paid/RUB по лабораторному контракту. В реальном API набор статусов и валют берут из его бизнес-модели, а не переносят это условие буквально.

## Почему Fault ловится до CommunicationException

FaultException наследует CommunicationException. Поэтому сначала обрабатывается declared FaultException<GetOrderFault>, затем необъявленный FaultException, и только после — общая транспортная/протокольная ошибка. TimeoutException обрабатывается отдельно.

Бизнес-решение опирается на Detail.Code, а не произвольный текст FaultReason. Объявленный Fault не всегда означает OrderNotFound, поэтому неизвестный code не превращается автоматически в отсутствие заказа. Код не печатает целый Fault, payload, адрес с credentials или security headers.

SoapCall отделяет завершение операции от закрытия канала. Ошибка вызова приводит к Abort и повторному выбросу исходной ошибки. При уже полученном ответе TimeoutException/CommunicationException из CloseAsync приводят к Abort и явному предупреждению, но ответ сохраняется. Иначе клиент мог бы повторить уже завершившуюся изменяющую операцию только из-за cleanup failure.

Безусловное `using` не следует переносить из примеров других версий WCF без проверки Dispose/DisposeAsync и их поведения при faulted channel. Здесь используется явный проверяемый путь CloseAsync/Abort. Источник о проблемах закрытия классического WCF client: [Microsoft — Close and Abort](https://learn.microsoft.com/en-us/dotnet/framework/wcf/samples/use-close-abort-release-wcf-client-resources); конкретные API этой главы проверены компиляцией на пакете 8.1.2.

## OfflineChecks.cs: проверки без HTTP-сервера

Создайте рядом с Program.cs файл OfflineChecks.cs:

```csharp
using System.Runtime.Serialization;
using System.ServiceModel;
using System.ServiceModel.Channels;
using System.Text;
using System.Xml;
using System.Xml.Linq;
using OrdersReference;

public static class OfflineChecks
{
    private const string Ns = "urn:handbook:orders:v1";
    private const string SoapNs = "http://schemas.xmlsoap.org/soap/envelope/";
    private const string Success = """
        <s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/">
          <s:Body>
            <GetOrderResponse xmlns="urn:handbook:orders:v1">
              <Status>Paid</Status><AmountMinor>2400</AmountMinor><Currency>RUB</Currency>
            </GetOrderResponse>
          </s:Body>
        </s:Envelope>
        """;
    private const string Fault = """
        <s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/">
          <s:Body><s:Fault>
            <faultcode>s:Client</faultcode><faultstring>Order was not found</faultstring>
            <detail><GetOrderFault xmlns="urn:handbook:orders:v1">
              <Code>OrderNotFound</Code>
            </GetOrderFault></detail>
          </s:Fault></s:Body>
        </s:Envelope>
        """;

    public static async Task RunAsync()
    {
        var serializer = new DataContractSerializer(typeof(GetOrderRequestBody), "GetOrder", Ns);
        using var request = Message.CreateMessage(MessageVersion.Soap11,
            Ns + "/GetOrder", new GetOrderRequestBody("o-42"), serializer);
        var encoder = new TextMessageEncodingBindingElement(
            MessageVersion.Soap11, Encoding.UTF8).CreateMessageEncoderFactory().Encoder;
        using var bytes = new MemoryStream();
        encoder.WriteMessage(request, bytes);
        bytes.Position = 0;
        var xml = XDocument.Load(bytes);
        XNamespace soap = SoapNs;
        XNamespace orders = Ns;
        Check(xml.Root?.Name == soap + "Envelope", "SOAP 1.1 envelope expected");
        Check(xml.Root?.Element(soap + "Body")?.Element(orders + "GetOrder")?
            .Element(orders + "OrderId")?.Value == "o-42", "Request payload mismatch");

        var response = ReadResponse(Success);
        Check(response.Status == "Paid" && response.AmountMinor == 2400 && response.Currency == "RUB",
            "Generated response contract should read the fixture");
        using (var reader = SafeReader(Fault))
        using (var message = Message.CreateMessage(reader, 16 * 1024, MessageVersion.Soap11))
        {
            Check(message.IsFault, "SOAP fault expected");
            var fault = MessageFault.CreateFault(message, 16 * 1024);
            var detail = fault.GetDetail<GetOrderFault>();
            Check(fault.Code.Name == "Client" && detail.Code == "OrderNotFound", "Fault detail mismatch");
        }
        Expect<SerializationException>(() =>
            ReadResponse(Success.Replace(Ns, "urn:wrong-contract")));
        Expect<XmlException>(() =>
            ReadResponse("<!DOCTYPE x [<!ENTITY test 'blocked'>]>" + Success));

        var closed = 0;
        var aborted = 0;
        var warnings = new List<string>();
        var value = await SoapCall.RunAsync(() => Task.FromResult(42),
            () => { closed++; return Task.CompletedTask; }, () => aborted++, warnings.Add);
        Check(value == 42 && closed == 1 && aborted == 0, "Success should close");

        var original = new TimeoutException("Simulated call timeout");
        try
        {
            await SoapCall.RunAsync(() => Task.FromException<int>(original),
                () => { closed++; return Task.CompletedTask; }, () => aborted++, warnings.Add);
            throw new InvalidOperationException("Timeout should propagate");
        }
        catch (TimeoutException error)
        {
            Check(ReferenceEquals(error, original) && closed == 1 && aborted == 1,
                "Failure should abort without closing or replacing the error");
        }
        value = await SoapCall.RunAsync(() => Task.FromResult(42),
            () => Task.FromException(new CommunicationException("Simulated close failure")),
            () => aborted++, warnings.Add);
        Check(value == 42 && aborted == 2 && warnings.Count == 1,
            "Close failure must preserve the received result and report cleanup failure");
        Console.WriteLine("SOAP: request, response, fault, namespace, DTD and cleanup verified offline.");
    }

    private static GetOrderResponseBody ReadResponse(string xml)
    {
        using var reader = SafeReader(xml);
        using var message = Message.CreateMessage(reader, 16 * 1024, MessageVersion.Soap11);
        using var body = message.GetReaderAtBodyContents();
        return (GetOrderResponseBody)(new DataContractSerializer(
            typeof(GetOrderResponseBody), "GetOrderResponse", Ns).ReadObject(body)
            ?? throw new SerializationException("Missing response"));
    }
    private static XmlReader SafeReader(string xml) => XmlReader.Create(new StringReader(xml),
        new XmlReaderSettings
        {
            DtdProcessing = DtdProcessing.Prohibit,
            XmlResolver = null,
            MaxCharactersInDocument = 64 * 1024
        });
    private static void Check(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }
    private static void Expect<T>(Action action) where T : Exception
    {
        try { action(); }
        catch (T) { return; }
        throw new InvalidOperationException($"Expected {typeof(T).Name}");
    }
}
```

Запуск:

```bash
dotnet run
```

Ожидаемый результат:

```text
SOAP: request, response, fault, namespace, DTD and cleanup verified offline.
```

Проверки используют generated-типы, WCF Message/encoder и fixtures SOAP 1.1. Они подтверждают форму запроса, чтение ответа и fault detail, ошибку корневого namespace и запрет DTD у явно созданного XML reader. Делегаты в SoapCall позволяют проверить успешное закрытие, Abort при ошибке операции и сохранение ответа при ошибке Close без сетевых соединений.

Это не полная XSD validation: DataContractSerializer может принимать некоторые отсутствующие/неизвестные поля по своим правилам. ReaderQuotas WCF и настройки standalone SafeReader — разные границы; DTD-проверка здесь относится к SafeReader. Поддержка HTTP SOAPAction, TLS, авторизации, обязательных headers и реального fault mapping должна проверяться отдельно на интеграционном стенде.

## Как вызвать свой совместимый сервис

Только для endpoint, который реализует именно показанный WSDL, задайте SOAP_ENDPOINT в окружении и выполните:

```bash
dotnet run -- --call
```

Тестовый GetOrder вызывает `o-42`; его нужно согласовать с данными своего стенда. Пример не отключает certificate validation и не вызывает placeholder автоматически. Для сервиса с WS-Security или другим WSDL сначала получают его metadata и проверяют поддержку требований в выбранной версии WCF Client. Наличие HTTPS endpoint не доказывает соответствие контракту.

Успешная генерация и offline-проверки не проверяют авторизацию, сертификаты, policy, действительную серверную схему и взаимодействие через proxy. Режим `--call` в ходе подготовки конспекта не запускался.

## Диагностика и повтор вызова

| Симптом | Что проверить |
|---|---|
| Content-Type не ожидается | SOAP 1.1/1.2, нужный endpoint, HTML-ответ gateway |
| Action не поддерживается | OperationContract Action и выбранный WSDL binding |
| Ошибка десериализации | QName wrapper, namespace, sequence, nil/optional и версия XSD |
| MustUnderstand Fault | Нужный WS-* header и поддержку его семантики |
| Timeout/CommunicationException | Стадию вызова, сеть, TLS и возможность неизвестного результата |
| Клиент перешёл в Faulted | Abort и создание нового клиента по политике адаптера |

Для изменяющих операций автоматический retry допустим только с установленным контрактом идемпотентности и проверки статуса. Новый экземпляр WCF client не создаёт такую гарантию. Для чтения GetOrder повтор обычно допустим по смыслу, но в примере retry отсутствует, чтобы не скрывать исходную ошибку и бюджет времени.

## Подводные камни

- Принимать любой XML-ответ за SOAP success.
- Делать бизнес-ветвление по локализованному FaultReason.
- Использовать default generated quotas без оценки размера ответа.
- Делить один mutable client между произвольными конкурентными вызовами без проверки его гарантий.
- Считать успешный Close частью подтверждения бизнес-транзакции сервера.
- Переносить настройки WSHttpBinding из .NET Framework без проверки поддержки в WCF Client.

## См. также

- [SOAP: сообщения, WSDL и безопасность](../../../backend/api-design/07-soap.md).
- [HttpClient: соединения, таймаут и чтение тела](../networking/01-httpclient.md).
- [Saga: внешний эффект и неизвестный результат](../../../architecture/microservices/12-saga.md).
- [WCF Client package 8.1.2](https://www.nuget.org/packages/System.ServiceModel.Http/8.1.2).
- [dotnet-svcutil 8.0.0](https://www.nuget.org/packages/dotnet-svcutil/8.0.0).

---

← [Сравнение протоколов](07-comparison.md) · [Оглавление раздела](README.md)

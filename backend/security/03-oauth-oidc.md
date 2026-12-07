[Главная](../../README.md) → [Backend](../README.md) → [Безопасность](README.md) → OAuth 2.0 и OpenID Connect

# OAuth 2.0 и OpenID Connect

> OAuth делегирует доступ к API, а OpenID Connect добавляет протокол входа и проверяемый результат аутентификации.

## Содержание

- [Участники и токены](#участники-и-токены)
- [Authorization Code и PKCE](#authorization-code-и-pkce)
- [Связывание запроса и ответа](#связывание-запроса-и-ответа)
- [Выбор потока](#выбор-потока)
- [Подводные камни](#подводные-камни)
- [См. также](#см-также)

## Участники и токены

Клиент запрашивает доступ, authorization server выдаёт разрешения и токены, resource server обслуживает защищённый API. Resource owner — владелец делегируемого доступа. В OIDC провайдер дополнительно удостоверяет пользователя перед клиентом.

| Артефакт | Для кого | Назначение |
|---|---|---|
| Authorization code | Клиент и token endpoint | Однократный обмен на токены |
| Access token | API | Доступ в пределах выданных полномочий |
| ID token | OIDC-клиент | Результат аутентификации пользователя |
| Refresh token | Authorization server | Получение новых токенов без повторного интерактивного входа |

OIDC использует scope `openid`. Клиент проверяет ID token, включая подпись, issuer, audience, время и применимые условия `nonce`. Идентичность пользователя связывают с парой issuer и subject: email может меняться и не является универсальным ключом. ID token не заменяет access token при вызове API. Источник: [OpenID Connect Core](https://openid.net/specs/openid-connect-core-1_0.html).

## Authorization Code и PKCE

Клиент создаёт случайный `code_verifier`, сохраняет его на время транзакции и вычисляет:

```text
code_challenge = BASE64URL(SHA256(ASCII(code_verifier)))
code_challenge_method = S256
```

```mermaid
sequenceDiagram
    participant B as Браузер
    participant C as Клиент
    participant A as Authorization server
    participant R as API
    C->>B: Перенаправление с challenge и state
    B->>A: Запрос авторизации
    A-->>B: Возврат code и state на redirect URI
    B->>C: Callback
    C->>A: Code и исходный verifier
    A-->>C: Токены
    C->>R: Access token
    R-->>C: Разрешённые данные
```

На token endpoint сервер сравнивает challenge с преобразованием verifier. Перехваченного code недостаточно без verifier. Для confidential client дополнительно нужна предусмотренная протоколом аутентификация клиента: PKCE её не заменяет. Браузерное приложение не может надёжно хранить общий client secret. Источник: [RFC 7636](https://www.rfc-editor.org/rfc/rfc7636.html).

## Связывание запроса и ответа

`state` связывает callback с начатой клиентом транзакцией и защищается от подмены; `nonce` связывает ID token с запросом OIDC, когда используется. PKCE связывает обмен code с инициатором. Эти значения имеют разные назначения; протокольную проверку лучше поручить поддерживаемому OIDC middleware.

Redirect URI регистрируется заранее и проверяется строго. Нельзя превращать callback или параметр возврата в открытый redirect. Дополнительные меры против mix-up включают проверку issuer и привязку транзакции к выбранному провайдеру. Основание: [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html).

## Выбор потока

Для интерактивного входа основным вариантом служит Authorization Code + PKCE. Implicit не рекомендуется для новых решений; password grant использовать нельзя согласно актуальным требованиям OAuth Security BCP. Для служебного клиента без пользователя применяется Client Credentials: такой токен представляет приложение, поэтому правила доступа должны учитывать отсутствие пользователя. Источник: [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html).

Проектный вариант для веб-интерфейса — backend-for-frontend: backend завершает OIDC-вход и хранит токены, браузер получает cookie. Это меняет место хранения credentials, но сохраняет необходимость защиты cookie-запросов от CSRF и интерфейса от XSS.

## Подводные камни

- Принимать access token любого issuer только потому, что он похож на JWT.
- Применять Client Credentials к действиям, которым нужна личность пользователя.
- Записывать code, verifier или токены в логи callback.
- Реализовывать собственную проверку OIDC по нескольким распарсенным полям.

## См. также

- [Cookies и сессии](02-cookies-sessions.md).
- [JWT, refresh tokens и logout](04-jwt-refresh-logout.md).

---

← [Cookies и сессии](02-cookies-sessions.md) · [Оглавление раздела](README.md) · [JWT и отзыв](04-jwt-refresh-logout.md) →

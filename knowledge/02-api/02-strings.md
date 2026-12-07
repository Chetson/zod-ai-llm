---
title: "Строки и строковые форматы"
description: "Строковые схемы Zod, встроенные форматы (email, URL, UUID, datetime и другие) и шаблонные литералы."
source: "https://zod.dev/api#strings"
category: "api"
tags:
  - zod
  - api
  - strings
  - formats
  - template-literals
---

## Строки

Zod предоставляет ряд встроенных API для валидации и преобразования строк. Чтобы выполнить некоторые распространённые проверки строк:

**Zod**

```ts
z.string().max(5);
z.string().min(5);
z.string().length(5);
z.string().nonempty(); // alias for .min(1)
z.string().regex(/^[a-z]+$/);
z.string().startsWith("aaa");
z.string().endsWith("zzz");
z.string().includes("---");
z.string().uppercase();
z.string().lowercase();
```

**Zod Mini**

```ts
z.string().check(z.maxLength(5));
z.string().check(z.minLength(5));
z.string().check(z.length(5));
z.string().check(z.minLength(1)); // alias for .nonempty()
z.string().check(z.regex(/^[a-z]+$/));
z.string().check(z.startsWith("aaa"));
z.string().check(z.endsWith("zzz"));
z.string().check(z.includes("---"));
z.string().check(z.uppercase());
z.string().check(z.lowercase());
```

Длина измеряется в кодовых точках Unicode, а не в кодовых единицах UTF-16. Эмодзи вне Basic Multilingual Plane считаются за одну кодовую точку, а комбинируемые символы (combining marks) и ZWJ-последовательности — за несколько.

```ts
z.string().length(1).parse("😀"); // one code point, two UTF-16 units
z.string().length(2).parse("e\u0301"); // "é" — an e plus a combining acute
z.string().length(3).parse("🧑‍🍼"); // person + ZWJ + baby bottle
```

Чтобы выполнить простые преобразования строк:

**Zod**

```ts
z.string().trim(); // trim whitespace
z.string().toLowerCase(); // toLowerCase
z.string().toUpperCase(); // toUpperCase
z.string().normalize(); // normalize unicode characters
```

**Zod Mini**

```ts
z.string().check(z.trim()); // trim whitespace
z.string().check(z.toLowerCase()); // toLowerCase
z.string().check(z.toUpperCase()); // toUpperCase
z.string().check(z.normalize()); // normalize unicode characters
```

## Строковые форматы

Чтобы валидировать данные по некоторым распространённым строковым форматам:

```ts
z.email();
z.uuid();
z.url();
z.httpUrl();       // http or https URLs only
z.hostname();
z.e164();          // E.164 phone numbers
z.emoji();         // validates a single emoji character
z.base64();
z.base64url();
z.hex();
z.jwt();
z.nanoid();
z.cuid();
z.cuid2();
z.ulid();
z.ipv4();
z.ipv6();
z.mac();
z.cidrv4();        // ipv4 CIDR block
z.cidrv6();        // ipv6 CIDR block
z.creditCard();    // credit card number (Luhn checksum)
z.currencyCode();  // ISO 4217 currency code
z.iban();          // IBAN (ISO 7064 mod-97 checksum)
z.hash("sha256");  // or "sha1", "sha384", "sha512", "md5"
z.iso.date();
z.iso.time();
z.iso.datetime();
z.iso.duration();
```

### Электронные адреса

Чтобы валидировать адреса электронной почты:

```ts
z.email();
```

По умолчанию Zod использует сравнительно строгое регулярное выражение для email, рассчитанное на валидацию обычных адресов с распространёнными символами. Оно примерно соответствует правилам, которые применяет Gmail. Подробнее об этом регулярном выражении — в [этой публикации](https://colinhacks.com/essays/reasonable-email-regex).

```ts
/^(?!\.)(?!.*\.\.)([a-z0-9_'+\-\.]*)[a-z0-9_+-]@([a-z0-9][a-z0-9\-]*\.)+[a-z]{2,}$/i
```

Чтобы настроить поведение валидации email, можно передать собственное регулярное выражение в параметр `pattern`.

```ts
z.email({ pattern: /your regex here/ });
```

Zod экспортирует несколько полезных регулярных выражений, которые вы можете использовать.

```ts
// Zod's default email regex
z.email();
z.email({ pattern: z.regexes.email }); // equivalent

// the regex used by browsers to validate input[type=email] fields
// https://developer.mozilla.org/en-US/docs/Web/HTML/Element/input/email
z.email({ pattern: z.regexes.html5Email });

// the classic emailregex.com regex (RFC 5322)
z.email({ pattern: z.regexes.rfc5322Email });

// a loose regex that allows Unicode (good for intl emails)
z.email({ pattern: z.regexes.unicodeEmail });
```

### UUID

Чтобы валидировать UUID:

```ts
z.uuid();
```

Чтобы указать конкретную версию UUID:

```ts
// supports "v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8"
z.uuid({ version: "v4" });

// for convenience
z.uuidv4();
z.uuidv6();
z.uuidv7();
```

Спецификация UUID RFC 9562/4122 требует, чтобы первые два бита байта 8 были `10`. Другие идентификаторы, похожие на UUID, это ограничение не накладывают. Чтобы валидировать любой идентификатор, похожий на UUID:

```ts
z.guid();
```

### URL

Чтобы валидировать любой URL, совместимый с WHATWG:

```ts
const schema = z.url();

schema.parse("https://example.com"); // ✅
schema.parse("http://localhost"); // ✅
schema.parse("mailto:noreply@zod.dev"); // ✅
```

Как видите, эта проверка довольно мягкая. Внутри используется конструктор `new URL()` для валидации входных данных; такое поведение может различаться в зависимости от платформы и среды выполнения (runtime), но это самый строгий способ валидации URI/URL в любой среде выполнения JS. 

Чтобы валидировать имя хоста по конкретному регулярному выражению:

```ts
const schema = z.url({ hostname: /^example\.com$/ });

schema.parse("https://example.com"); // ✅
schema.parse("https://zombo.com"); // ❌
```

Чтобы валидировать протокол по конкретному регулярному выражению, используйте параметр `protocol`.

```ts
const schema = z.url({ protocol: /^https$/ });

schema.parse("https://example.com"); // ✅
schema.parse("http://example.com"); // ❌
```

> **Примечание.** **Веб-URL (Web URLs)** — во многих случаях вам нужно валидировать именно веб-URL. Используйте `z.httpUrl()`:
>
> ```ts
> z.httpUrl();
>
> // equivalent to
> z.url({
>   protocol: /^https?$/,
>   hostname: z.regexes.domain
> });
> ```
>
> Это ограничивает протокол значениями `http`/`https` и гарантирует, что имя хоста является корректным доменным именем согласно регулярному выражению `z.regexes.domain`:
>
> ```ts
> /^(?=.{1,253}$)([a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$/
> ```

Чтобы нормализовать URL, используйте флаг `normalize`. Он перезаписывает входное значение [нормализованным URL](https://chatgpt.com/share/6881547f-bebc-800f-9093-f5981e277c2c), который возвращает `new URL()`.

```ts
new URL("HTTP://ExAmPle.com:80/./a/../b?X=1#f oo").href
// => "http://example.com/b?X=1#f%20oo"
```

### Номера телефонов

Чтобы валидировать номера телефонов в формате E.164:

```ts
const phone = z.e164();

phone.parse("+15555555555"); // ✅
phone.parse("555-555-5555"); // ❌
```

Эта схема валидирует строки с ведущим `+`, ненулевым кодом страны и от 7 до 15 цифр в сумме.

### Даты и время ISO

Как вы могли заметить, строковые схемы Zod включают несколько проверок, связанных с датой и временем. Эти проверки основаны на регулярных выражениях, поэтому они не так строги, как полноценная библиотека дат и времени. Тем не менее они очень удобны для валидации пользовательского ввода.

Метод `z.iso.datetime()` принимает строгое подмножество ISO 8601; по умолчанию смещения часовых поясов не допускаются:

```ts
const datetime = z.iso.datetime();

datetime.parse("2020-01-01T06:15:00Z"); // ✅
datetime.parse("2020-01-01T06:15:00.123Z"); // ✅
datetime.parse("2020-01-01T06:15:00.123456Z"); // ✅ (arbitrary precision)
datetime.parse("2020-01-01T06:15:00+02:00"); // ❌ (offsets not allowed)
datetime.parse("2020-01-01T06:15:00"); // ❌ (local not allowed)
```

Чтобы разрешить смещения часовых поясов:

```ts
const datetime = z.iso.datetime({ offset: true });

// allows timezone offsets
datetime.parse("2020-01-01T06:15:00+02:00"); // ✅

// basic offsets not allowed
datetime.parse("2020-01-01T06:15:00+02");    // ❌
datetime.parse("2020-01-01T06:15:00+0200");  // ❌

// Z is still supported
datetime.parse("2020-01-01T06:15:00Z"); // ✅ 
```

Чтобы разрешить даты и время без часового пояса (unqualified):

```ts
const schema = z.iso.datetime({ local: true });
schema.parse("2020-01-01T06:15:01"); // ✅
schema.parse("2020-01-01T06:15"); // ✅ seconds optional
schema.parse("2020-01-01T06:15:00Z"); // ✅
schema.parse("2020-01-01T06:15Z"); // ❌ (a `Z` requires seconds)
```

Чтобы ограничить допустимую точность времени (`precision`). По умолчанию секунды обязательны, а доли секунды могут иметь произвольную точность. RFC 3339 требует указывать секунды везде, где присутствует `Z` или смещение, поэтому опускать их может только неквалифицированная форма, которую добавляет `local`.

```ts
const a = z.iso.datetime();
a.parse("2020-01-01T06:15Z"); // ❌ (seconds required)
a.parse("2020-01-01T06:15:00Z"); // ✅
a.parse("2020-01-01T06:15:00.123Z"); // ✅

const b = z.iso.datetime({ precision: -1 }); // minute precision (no seconds)
b.parse("2020-01-01T06:15Z"); // ✅
b.parse("2020-01-01T06:15:00Z"); // ❌
b.parse("2020-01-01T06:15:00.123Z"); // ❌

const c = z.iso.datetime({ precision: 0 }); // second precision only
c.parse("2020-01-01T06:15Z"); // ❌
c.parse("2020-01-01T06:15:00Z"); // ✅
c.parse("2020-01-01T06:15:00.123Z"); // ❌

const d = z.iso.datetime({ precision: 3 }); // millisecond precision only
d.parse("2020-01-01T06:15Z"); // ❌
d.parse("2020-01-01T06:15:00Z"); // ❌
d.parse("2020-01-01T06:15:00.123Z"); // ✅
```

Чтобы принимать точность до минуты наряду с остальными, объедините две схемы — ни один вариант `precision` не покрывает оба случая.

```ts
const mixed = z.union([z.iso.datetime(), z.iso.datetime({ precision: -1 })]);
mixed.parse("2020-01-01T06:15Z"); // ✅
mixed.parse("2020-01-01T06:15:00.123Z"); // ✅
mixed.parse("2020-01-01T06:15"); // ❌ (still qualified-only)
```

### Даты ISO

Метод `z.iso.date()` валидирует строки в формате `YYYY-MM-DD`.

```ts
const date = z.iso.date();

date.parse("2020-01-01"); // ✅
date.parse("2020-1-1"); // ❌
date.parse("2020-01-32"); // ❌
```

### Время ISO

Метод `z.iso.time()` валидирует строки в формате `HH:MM[:SS[.s+]]`. По умолчанию секунды необязательны, как и десятичные доли секунды.

```ts
const time = z.iso.time();

time.parse("03:15"); // ✅
time.parse("03:15:00"); // ✅
time.parse("03:15:00.9999999"); // ✅ (arbitrary precision)
```

Смещения любого вида не допускаются.

```ts
time.parse("03:15:00Z"); // ❌ (no `Z` allowed)
time.parse("03:15:00+02:00"); // ❌ (no offsets allowed)
```

Используйте параметр `precision`, чтобы ограничить допустимую десятичную точность.

```ts
z.iso.time({ precision: -1 }); // HH:MM (minute precision)
z.iso.time({ precision: 0 });  // HH:MM:SS (second precision)
z.iso.time({ precision: 1 });  // HH:MM:SS.s (decisecond precision)
z.iso.time({ precision: 2 });  // HH:MM:SS.ss (centisecond precision)
z.iso.time({ precision: 3 });  // HH:MM:SS.sss (millisecond precision)
```

### IP-адреса

```ts
const ipv4 = z.ipv4();
ipv4.parse("192.168.0.0"); // ✅

const ipv6 = z.ipv6();
ipv6.parse("2001:db8:85a3::8a2e:370:7334"); // ✅
```

### Блоки IP-адресов (CIDR)

Валидируйте диапазоны IP-адресов, заданные в [нотации CIDR](https://en.wikipedia.org/wiki/Classless_Inter-Domain_Routing).

```ts
const cidrv4 = z.cidrv4();
cidrv4.parse("192.168.0.0/24"); // ✅

const cidrv6 = z.cidrv6();
cidrv6.parse("2001:db8::/32"); // ✅
```

### MAC-адреса

Валидируйте стандартные 48-битные MAC-адреса [IEEE 802](https://en.wikipedia.org/wiki/MAC_address).

```ts
const mac = z.mac(); 
mac.parse("00:1A:2B:3C:4D:5E");  // ✅
mac.parse("00-1a-2b-3c-4d-5e");  // ❌ colon-delimited by default
mac.parse("001A:2B3C:4D5E");     // ❌ standard formats only
mac.parse("00:1A:2b:3C:4d:5E");  // ❌ no mixed case

// custom delimiter
const dashMac = z.mac({ delimiter: "-" });
dashMac.parse("00-1A-2B-3C-4D-5E"); // ✅
```

### Номера банковских карт

Валидируйте номер карты: от 12 до 19 цифр с корректной контрольной суммой [Luhn](https://en.wikipedia.org/wiki/Luhn_algorithm). Эмитент не определяется, поэтому карты любой платёжной системы принимаются.

```ts
const card = z.creditCard();
card.parse("4111111111111111");     // ✅
card.parse("4111 1111 1111 1111");  // ✅ single spaces
card.parse("4111-1111-1111-1111");  // ✅ single hyphens
card.parse("4111  1111 1111 1111"); // ❌ no repeated separators
card.parse(" 4111111111111111");    // ❌ no surrounding whitespace
card.parse("4111.1111.1111.1111");  // ❌ spaces and hyphens only
card.parse("4111111111111112");     // ❌ failed checksum
```

### Коды валют

Метод `z.currencyCode()` валидирует трёхбуквенные коды валют ISO 4217.

```ts
const currency = z.currencyCode();

currency.parse("USD"); // ✅
currency.parse("usd"); // ❌
currency.parse("ANG"); // ❌ withdrawn from ISO 4217
```

### IBAN

Валидируйте международный номер банковского счёта (IBAN): двухбуквенный код страны, две контрольные цифры и от 11 до 30 алфавитно-цифровых символов с корректной контрольной суммой [ISO 7064 MOD 97-10](https://en.wikipedia.org/wiki/International_Bank_Account_Number#Validating_the_IBAN). Реестр стран не проверяется, поэтому принимается любой код страны и длина счёта, установленная конкретной страной, не контролируется. Только электронный формат.

```ts
const iban = z.iban();
iban.parse("DE89370400440532013000");      // ✅
iban.parse("NO9386011117947");             // ✅
iban.parse("DE89 3704 0044 0532 0130 00"); // ❌ no spaces
iban.parse("de89370400440532013000");      // ❌ uppercase only
iban.parse("DE89370400440532013001");      // ❌ failed checksum
iban.parse("DE00000000000000000066");      // ❌ check digits are always 02–98
```

### JWT

Валидируйте [JSON Web Tokens](https://jwt.io/).

```ts
z.jwt();
z.jwt({ alg: "HS256" });
```

### Хеши

Чтобы валидировать значения криптографических хешей:

```ts
z.hash("md5");
z.hash("sha1");
z.hash("sha256");
z.hash("sha384");
z.hash("sha512");
```

По умолчанию `z.hash()` ожидает шестнадцатеричную кодировку, как это принято. Другую кодировку можно указать с помощью параметра `enc`:

```ts
z.hash("sha256", { enc: "hex" });       // default
z.hash("sha256", { enc: "base64" });    // base64 encoding
z.hash("sha256", { enc: "base64url" }); // base64url encoding (no padding)
```

#### Ожидаемые длины и выравнивание (padding)

| Алгоритм / Кодировка | `"hex"`  | `"base64"`  | `"base64url"`  |
|-----------|-----------|--------------|-----------------|
| `"md5"`   | 32        | 24 (22 + "==") | 22              |
| `"sha1"`  | 40        | 28 (27 + "=")  | 27              |
| `"sha256"`| 64        | 44 (43 + "=")  | 43              |
| `"sha384"`| 96        | 64 (no padding)| 64              |
| `"sha512"`| 128       | 88 (86 + "==") | 86              |

### Собственные форматы

Чтобы определить собственные строковые форматы:

```ts
const coolId = z.stringFormat("cool-id", (val)=>{
  // arbitrary validation here
  return val.length === 100 && val.startsWith("cool-");
});

// a regex is also accepted
z.stringFormat("cool-id", /^cool-[a-z0-9]{95}$/);
```

Эта схема будет порождать проблемы (issue) с кодом `"invalid_format"`, которые более информативны, чем ошибки `"custom"`, порождаемые уточнениями (refinement) или `z.custom()`.

```ts
myFormat.parse("invalid input!");
// ZodError: [
//   {
//     "code": "invalid_format",
//     "format": "cool-id",
//     "path": [],
//     "message": "Invalid cool-id"
//   }
// ]
```

## Шаблонные литералы

> Появилось в `zod@4.0`.

Чтобы определить схему шаблонного литерала:

```ts
const schema = z.templateLiteral([ "hello, ", z.string(), "!" ]);
// `hello, ${string}!`
```

API `z.templateLiteral` может обрабатывать любое количество строковых литералов (например, `"hello"`) и схем. Можно передать любую схему, выведенный тип которой (type inference) совместим с `string | number | bigint | boolean | null | undefined`.

```ts
z.templateLiteral([ "hi there" ]);
// `hi there`

z.templateLiteral([ "email: ", z.string() ]);
// `email: ${string}`

z.templateLiteral([ "high", z.literal(5) ]);
// `high5`

z.templateLiteral([ z.nullable(z.literal("grassy")) ]);
// `grassy` | `null`

z.templateLiteral([ z.number(), z.enum(["px", "em", "rem"]) ]);
// `${number}px` | `${number}em` | `${number}rem`
```

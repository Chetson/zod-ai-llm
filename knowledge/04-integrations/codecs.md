---
title: "Кодеки"
description: "Двунаправленные преобразования encode/decode, устройство кодирования и полезные кодеки."
source: "https://zod.dev/codecs"
category: "integrations"
tags:
  - zod
  - codecs
  - encode
  - decode
---

> Появились в `zod@4.1`.

Все схемы Zod могут обрабатывать входные данные как в прямом, так и в обратном направлении:

- **Прямое (forward)**: из `Input` в `Output`
  - `.parse()`
  - `.decode()`
- **Обратное (backward)**: из `Output` в `Input`
  - `.encode()`

В большинстве случаев это различие не имеет значения. Типы входа и выхода совпадают, поэтому между «прямым» и «обратным» направлением нет никакой разницы.

**Zod**

```ts
const schema = z.string();

type Input = z.input<typeof schema>;    // string
type Output = z.output<typeof schema>;  // string

schema.parse("asdf");   // => "asdf"
schema.decode("asdf");  // => "asdf"
schema.encode("asdf");  // => "asdf"
```

**Zod Mini**

```ts
const schema = z.string();

type Input = z.input<typeof schema>;    // string
type Output = z.output<typeof schema>;  // string

z.parse(schema, "asdf");   // => "asdf"
z.decode(schema, "asdf");  // => "asdf"
z.encode(schema, "asdf");  // => "asdf"
```


Однако некоторые типы схем приводят к расхождению типов входа и выхода, в частности `z.codec()`. Кодеки — это особый тип схемы, который определяет *двунаправленное преобразование* между двумя другими схемами.

```ts
const stringToDate = z.codec(
  z.iso.datetime(),  // input schema: ISO date string
  z.date(),          // output schema: Date object
  {
    decode: (isoString) => new Date(isoString), // ISO string → Date
    encode: (date) => date.toISOString(),       // Date → ISO string
  }
);
```

В таких случаях `z.decode()` и `z.encode()` ведут себя совершенно по-разному.

**Zod**

```ts
stringToDate.decode("2024-01-15T10:30:00.000Z")
// => Date

stringToDate.encode(new Date("2024-01-15T10:30:00.000Z"))
// => string
```

**Zod Mini**

```ts
z.decode(stringToDate, "2024-01-15T10:30:00.000Z")
// => Date

z.encode(stringToDate, new Date("2024-01-15T10:30:00.000Z"))
// => string
```

> **Примечание** — В самих направлениях или терминологии здесь нет ничего особенного. Вместо того чтобы выполнять *кодирование* с помощью кодека `A -> B`, можно вместо этого выполнять *декодирование* с помощью кодека `B -> A`. Использование терминов «decode» и «encode» — лишь соглашение.

Это особенно полезно при разборе данных на границе сети. Вы можете использовать одну и ту же схему Zod и на клиенте, и на сервере, а затем с помощью этой единственной схемы преобразовывать данные между удобным для передачи по сети форматом (скажем, JSON) и более богатым представлением в JavaScript.

![Кодирование и декодирование данных кодеками через границу сети](https://zod.dev/codecs/codecs-network-light.svg)

### Инвертирование кодеков

Используйте `z.invertCodec()`, чтобы получить обратный кодек из существующего. Возвращаемый кодек меняет местами входную и выходную схемы, а затем меняет местами преобразования `decode` и `encode`.

**Zod**

```ts
const dateToString = z.invertCodec(stringToDate);

dateToString.decode(new Date("2024-01-15T10:30:00.000Z"));
// => string

dateToString.encode("2024-01-15T10:30:00.000Z");
// => Date
```

**Zod Mini**

```ts
const dateToString = z.invertCodec(stringToDate);

z.decode(dateToString, new Date("2024-01-15T10:30:00.000Z"));
// => string

z.encode(dateToString, "2024-01-15T10:30:00.000Z");
// => Date
```

`z.invertCodec()` инвертирует только тот кодек, который вы ему передаёте. Он не инвертирует рекурсивно кодеки, вложенные в другую схему; инвертируйте такие кодеки там, где вы определяете обращённую схему.

### Композируемость

> **Примечание** — Вы можете использовать `z.encode()` и `z.decode()` с любой схемой. Она не обязательно должна быть `ZodCodec`.

Кодеки — это такие же схемы, как и любые другие. Вы можете вкладывать их в объекты, массивы, конвейеры (pipes) и т. д. На то, где их можно использовать, нет никаких ограничений!

```ts
const payloadSchema = z.object({ 
  startDate: stringToDate 
});

payloadSchema.decode({
  startDate: "2024-01-15T10:30:00.000Z"
}); // => { startDate: Date }
```


### Типобезопасные входные данные

Хотя `.parse()` и `.decode()` ведут себя одинаково во *время выполнения*, у них разные сигнатуры типов. Метод `.parse()` принимает на вход `unknown` и возвращает значение, соответствующее выведенному *выходному типу* схемы. В отличие от него, функции `z.decode()` и `z.encode()` имеют *строго типизированные входные данные*.

```ts
stringToDate.parse(12345); 
// no complaints from TypeScript (fails at runtime)

stringToDate.decode(12345); 
// ❌ TypeScript error: Argument of type 'number' is not assignable to parameter of type 'string'.

stringToDate.encode(12345); 
// ❌ TypeScript error: Argument of type 'number' is not assignable to parameter of type 'Date'.
```

Почему есть разница? Кодирование и декодирование подразумевают *преобразование*. Во многих случаях входные данные для этих методов уже строго типизированы в коде приложения, поэтому `z.decode`/`z.encode` принимают строго типизированные входные данные, чтобы выявлять ошибки на этапе компиляции.
Ниже приведена диаграмма, демонстрирующая различия между сигнатурами типов для `parse()`, `decode()` и `encode()`.

![Диаграмма направленности кодеков, показывающая двунаправленное преобразование между входной и выходной схемами](https://zod.dev/codecs/codecs-light.png)

### Асинхронные и безопасные варианты

Как и в случае с `.transform()` и `.refine()`, кодеки поддерживают асинхронные преобразования.

```ts
const asyncCodec = z.codec(z.string(), z.number(), {
  decode: async (str) => Number(str),
  encode: async (num) => num.toString(),
});
```

Как и в случае с обычным `parse()`, существуют «безопасные» (safe) и «асинхронные» (async) варианты `decode()` и `encode()`.

```ts
stringToDate.decode("2024-01-15T10:30:00.000Z"); 
// => Date

stringToDate.decodeAsync("2024-01-15T10:30:00.000Z"); 
// => Promise<Date>

stringToDate.safeDecode("2024-01-15T10:30:00.000Z"); 
// => { success: true, data: Date } | { success: false, error: ZodError }

stringToDate.safeDecodeAsync("2024-01-15T10:30:00.000Z"); 
// => Promise<{ success: true, data: Date } | { success: false, error: ZodError }>
```

## Как работает кодирование

Есть несколько тонкостей в том, как некоторые схемы Zod «обращают» своё поведение при разборе.

### Кодеки

Здесь всё довольно очевидно. Кодеки инкапсулируют двунаправленное преобразование между двумя типами. `z.decode()` запускает преобразование `decode`, чтобы превратить входные данные в разобранное значение, а `z.encode()` запускает преобразование `encode`, чтобы сериализовать его обратно.

```ts
const stringToDate = z.codec(
  z.iso.datetime(),  // input schema: ISO date string
  z.date(),          // output schema: Date object
  {
    decode: (isoString) => new Date(isoString), // ISO string → Date
    encode: (date) => date.toISOString(),       // Date → ISO string
  }
);

stringToDate.decode("2024-01-15T10:30:00.000Z"); 
// => Date

stringToDate.encode(new Date("2024-01-15")); 
// => string
```


### Конвейеры (Pipes)

> **Интересный факт** — Внутри кодеки реализованы как *подклассы* конвейеров с «промежуточной» (interstitial) логикой преобразования.

При обычном декодировании схема `ZodPipe<A, B>` сначала разбирает данные с помощью `A`, а затем передаёт их в `B`. Как и следовало ожидать, при кодировании данные сначала кодируются с помощью `B`, а затем передаются в `A`.

### Уточнения (Refinements)

Все проверки (`.refine()`, `.min()`, `.max()` и т. д.) по-прежнему выполняются в обоих направлениях.

```ts
const schema = stringToDate.refine((date) => date.getFullYear() >= 2000, "Must be this millennium");

schema.encode(new Date("2000-01-01"));
// => Date

schema.encode(new Date("1999-01-01"));
// => ❌ ZodError: [
//   {
//     "code": "custom",
//     "path": [],
//     "message": "Must be this millennium"
//   }
// ]
```

Чтобы избежать неожиданных ошибок в вашей собственной логике `.refine()`, Zod выполняет два «прохода» (passes) во время `z.encode()`. Первый проход гарантирует, что входной тип соответствует ожидаемому типу (без ошибок `invalid_type`). Если он проходит, Zod выполняет второй проход, который запускает логику уточнения.

Этот подход также поддерживает «мутирующие преобразования» (mutating transforms), такие как `z.string().trim()` или `z.string().toLowerCase()`:

```ts
const schema = z.string().trim();

schema.decode("  hello  ");
// => "hello"

schema.encode("  hello  ");
// => "hello"
```

### Значения по умолчанию и prefault

Значения по умолчанию (defaults) и prefault применяются только в «прямом» направлении.
```ts
const stringWithDefault = z.string().default("hello");

stringWithDefault.decode(undefined); 
// => "hello"

stringWithDefault.encode(undefined); 
// => ZodError: Expected string, received undefined
```

Когда вы прикрепляете значение по умолчанию к схеме, входной тип становится опциональным (`| undefined`), а выходной — нет. Поэтому `undefined` не является допустимым входным значением для `z.encode()`, и значения по умолчанию/prefault не будут применены.

### Catch

Аналогично, `.catch()` применяется только в «прямом» направлении.

```ts
const stringWithCatch = z.string().catch("hello");

stringWithCatch.decode(1234); 
// => "hello"

stringWithCatch.encode(1234); 
// => ZodError: Expected string, received number
```

### Stringbool

> **Примечание** — [Stringbool](https://zod.dev/api#stringbool) появился до введения кодеков в Zod. С тех пор он был внутренне перереализован как кодек.

API `z.stringbool()` преобразует строковые значения (`"true"`, `"false"`, `"yes"`, `"no"` и т. д.) в `boolean`. По умолчанию во время `z.encode()` он преобразует `true` в `"true"`, а `false` — в `"false"`.

```ts
const stringbool = z.stringbool();

stringbool.decode("true");  // => true
stringbool.decode("false"); // => false

stringbool.encode(true);    // => "true"
stringbool.encode(false);   // => "false"
```

Если вы задаёте собственный набор значений `truthy` и `falsy`, вместо этого будет использоваться *первый элемент массива*.

```ts
const stringbool = z.stringbool({ truthy: ["yes", "y"], falsy: ["no", "n"] });

stringbool.encode(true);    // => "yes"
stringbool.encode(false);   // => "no"
```

### Преобразования (Transforms)

⚠️ — API `.transform()` реализует *однонаправленное* преобразование. Если в вашей схеме где-либо присутствует `.transform()`, попытка выполнить операцию `z.encode()` выбросит *ошибку во время выполнения* (не `ZodError`).

```ts
const schema = z.string().transform(val => val.length);

schema.encode(1234); 
// ❌ Error: Encountered unidirectional transform during encode: ZodTransform
```


## Полезные кодеки

Ниже приведены реализации множества часто необходимых кодеков. Ради возможности настройки они не включены в сам Zod как первоклассные API. Вместо этого скопируйте их в свой проект и измените по необходимости.

> **Примечание** — Реализации кодеков ниже проверены на корректность.

### `stringToNumber`

Преобразует строковые представления чисел в JavaScript-тип `number` с помощью `parseFloat()`.

```ts
const stringToNumber = z.codec(z.string().regex(z.regexes.number), z.number(), {
  decode: (str) => Number.parseFloat(str),
  encode: (num) => num.toString(),
});

stringToNumber.decode("42.5");  // => 42.5
stringToNumber.encode(42.5);    // => "42.5"
```

### `stringToInt`

Преобразует строковые представления целых чисел в JavaScript-тип `number` с помощью `parseInt()`.

```ts
const stringToInt = z.codec(z.string().regex(z.regexes.integer), z.int(), {
  decode: (str) => Number.parseInt(str, 10),
  encode: (num) => num.toString(),
});

stringToInt.decode("42");  // => 42
stringToInt.encode(42);    // => "42"
```

### `stringToBigInt`

Преобразует строковые представления в JavaScript-тип `bigint`.

```ts
const stringToBigInt = z.codec(z.string(), z.bigint(), {
  decode: (str) => BigInt(str),
  encode: (bigint) => bigint.toString(),
});

stringToBigInt.decode("12345");  // => 12345n
stringToBigInt.encode(12345n);   // => "12345"
```

### `numberToBigInt`

Преобразует JavaScript-тип `number` в тип `bigint`.

```ts
const numberToBigInt = z.codec(z.int(), z.bigint(), {
  decode: (num) => BigInt(num),
  encode: (bigint) => Number(bigint),
});

numberToBigInt.decode(42);   // => 42n
numberToBigInt.encode(42n);  // => 42
```

### `isoDatetimeToDate`

Преобразует строки даты-времени ISO в объекты JavaScript `Date`.

```ts
const isoDatetimeToDate = z.codec(z.iso.datetime(), z.date(), {
  decode: (isoString) => new Date(isoString),
  encode: (date) => date.toISOString(),
});

isoDatetimeToDate.decode("2024-01-15T10:30:00.000Z");  // => Date object
isoDatetimeToDate.encode(new Date("2024-01-15"));       // => "2024-01-15T00:00:00.000Z"
```

### `epochSecondsToDate`

Преобразует метки времени Unix (секунды с начала эпохи) в объекты JavaScript `Date`.

```ts
const epochSecondsToDate = z.codec(z.int().min(0), z.date(), {
  decode: (seconds) => new Date(seconds * 1000),
  encode: (date) => Math.floor(date.getTime() / 1000),
});

epochSecondsToDate.decode(1705314600);  // => Date object
epochSecondsToDate.encode(new Date());  // => Unix timestamp in seconds
```

### `epochMillisToDate`

Преобразует метки времени Unix (миллисекунды с начала эпохи) в объекты JavaScript `Date`.

```ts
const epochMillisToDate = z.codec(z.int().min(0), z.date(), {
  decode: (millis) => new Date(millis),
  encode: (date) => date.getTime(),
});

epochMillisToDate.decode(1705314600000);  // => Date object
epochMillisToDate.encode(new Date());     // => Unix timestamp in milliseconds
```

### `json(schema)`

Разбирает строки JSON в структурированные данные и сериализует обратно в JSON. Эта обобщённая функция принимает выходную схему для валидации разобранных данных JSON.

```ts
const jsonCodec = <T extends z.core.$ZodType>(schema: T) =>
  z.codec(z.string(), schema, {
    decode: (jsonString, ctx) => {
      try {
        return JSON.parse(jsonString);
      } catch (err: any) {
        ctx.issues.push({
          code: "invalid_format",
          format: "json",
          input: jsonString,
          message: err.message,
        });
        return z.NEVER;
      }
    },
    encode: (value) => JSON.stringify(value),
  });
```

Пример использования с конкретной схемой:

```ts
const jsonToObject = jsonCodec(z.object({ name: z.string(), age: z.number() }));

jsonToObject.decode('{"name":"Alice","age":30}');  
// => { name: "Alice", age: 30 }

jsonToObject.encode({ name: "Bob", age: 25 });     
// => '{"name":"Bob","age":25}'

jsonToObject.decode('~~invalid~~'); 
// ZodError: [
//   {
//     "code": "invalid_format",
//     "format": "json",
//     "path": [],
//     "message": "Unexpected token '~', \"~~invalid~~\" is not valid JSON"
//   }
// ]
```

### `utf8ToBytes`

Преобразует строки UTF-8 в байтовые массивы `Uint8Array`.

```ts
const utf8ToBytes = z.codec(z.string(), z.instanceof(Uint8Array), {
  decode: (str) => new TextEncoder().encode(str),
  encode: (bytes) => new TextDecoder().decode(bytes),
});

utf8ToBytes.decode("Hello, 世界!");  // => Uint8Array
utf8ToBytes.encode(bytes);          // => "Hello, 世界!"
```

### `bytesToUtf8`

Преобразует байтовые массивы `Uint8Array` в строки UTF-8.

```ts
const bytesToUtf8 = z.codec(z.instanceof(Uint8Array), z.string(), {
  decode: (bytes) => new TextDecoder().decode(bytes),
  encode: (str) => new TextEncoder().encode(str),
});

bytesToUtf8.decode(bytes);          // => "Hello, 世界!"
bytesToUtf8.encode("Hello, 世界!");  // => Uint8Array
```

### `base64ToBytes`

Преобразует строки base64 в байтовые массивы `Uint8Array` и обратно.

```ts
const base64ToBytes = z.codec(z.base64(), z.instanceof(Uint8Array), {
  decode: (base64String) => z.util.base64ToUint8Array(base64String),
  encode: (bytes) => z.util.uint8ArrayToBase64(bytes),
});

base64ToBytes.decode("SGVsbG8=");  // => Uint8Array([72, 101, 108, 108, 111])
base64ToBytes.encode(bytes);       // => "SGVsbG8="
```

### `base64urlToBytes`

Преобразует строки base64url (URL-безопасный base64) в байтовые массивы `Uint8Array`.

```ts
const base64urlToBytes = z.codec(z.base64url(), z.instanceof(Uint8Array), {
  decode: (base64urlString) => z.util.base64urlToUint8Array(base64urlString),
  encode: (bytes) => z.util.uint8ArrayToBase64url(bytes),
});

base64urlToBytes.decode("SGVsbG8");  // => Uint8Array([72, 101, 108, 108, 111])
base64urlToBytes.encode(bytes);      // => "SGVsbG8"
```

### `hexToBytes`

Преобразует шестнадцатеричные строки в байтовые массивы `Uint8Array` и обратно.

```ts
const hexToBytes = z.codec(z.hex(), z.instanceof(Uint8Array), {
  decode: (hexString) => z.util.hexToUint8Array(hexString),
  encode: (bytes) => z.util.uint8ArrayToHex(bytes),
});

hexToBytes.decode("48656c6c6f");     // => Uint8Array([72, 101, 108, 108, 111])
hexToBytes.encode(bytes);            // => "48656c6c6f"
```

### `stringToURL`

Преобразует строки URL в объекты JavaScript `URL`.

```ts
const stringToURL = z.codec(z.url(), z.instanceof(URL), {
  decode: (urlString) => new URL(urlString),
  encode: (url) => url.href,
});

stringToURL.decode("https://example.com/path");  // => URL object
stringToURL.encode(new URL("https://example.com"));  // => "https://example.com/"
```

### `stringToHttpURL`

Преобразует строки URL HTTP/HTTPS в объекты JavaScript `URL`.

```ts
const stringToHttpURL = z.codec(z.httpUrl(), z.instanceof(URL), {
  decode: (urlString) => new URL(urlString),
  encode: (url) => url.href,
});

stringToHttpURL.decode("https://api.example.com/v1");  // => URL object
stringToHttpURL.encode(url);                           // => "https://api.example.com/v1"
```

### `uriComponent`

Кодирует и декодирует компоненты URI с помощью `encodeURIComponent()` и `decodeURIComponent()`.

```ts
const uriComponent = z.codec(z.string(), z.string(), {
  decode: (encodedString) => decodeURIComponent(encodedString),
  encode: (decodedString) => encodeURIComponent(decodedString),
});

uriComponent.decode("Hello%20World%21");  // => "Hello World!"
uriComponent.encode("Hello World!");      // => "Hello%20World!"
```

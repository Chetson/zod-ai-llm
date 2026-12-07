---
title: "Кодеки, конвейеры и преобразования"
description: "Двунаправленные кодеки, конвейеры проверок и преобразования данных в Zod."
source: "https://zod.dev/api#codecs"
category: "api"
tags:
  - zod
  - api
  - codecs
  - pipes
  - transforms
---

## Кодеки

> Появились в `zod@4.1`. Дополнительную информацию см. на отдельной странице [Codecs](https://zod.dev/codecs).

Кодеки (codecs) — это особый вид схем, реализующий *двунаправленные преобразования* между двумя другими схемами.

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

Обычная операция `.parse()` выполняет *прямое преобразование* (forward transform). Она вызывает функцию `decode` кодека.

```ts
stringToDate.parse("2024-01-15T10:30:00.000Z"); // => Date
```

В качестве альтернативы можно использовать функцию верхнего уровня `z.decode()`. В отличие от `.parse()` (которая принимает входные данные типа `unknown`), `z.decode()` ожидает строго типизированный вход (`string` в этом примере).

```ts
z.decode(stringToDate, "2024-01-15T10:30:00.000Z"); // => Date
```

Чтобы выполнить *обратное преобразование* (reverse transform), используйте обратную операцию: `z.encode()`.

```ts
z.encode(stringToDate, new Date("2024-01-15")); // => "2024-01-15T00:00:00.000Z"
```

Используйте `z.invertCodec()`, чтобы получить новый кодек с переставленными входной и выходной схемами.

```ts
const dateToString = z.invertCodec(stringToDate);

z.decode(dateToString, new Date("2024-01-15")); // => string
z.encode(dateToString, "2024-01-15T00:00:00.000Z"); // => Date
```

Дополнительную информацию см. на отдельной странице [Codecs](https://zod.dev/codecs). На этой странице приведены реализации часто необходимых кодеков, которые можно скопировать в свой проект:

- [**`stringToNumber`**](https://zod.dev/codecs#stringtonumber)
- [**`stringToInt`**](https://zod.dev/codecs#stringtoint)
- [**`stringToBigInt`**](https://zod.dev/codecs#stringtobigint)
- [**`numberToBigInt`**](https://zod.dev/codecs#numbertobigint)
- [**`isoDatetimeToDate`**](https://zod.dev/codecs#isodatetimetodate)
- [**`epochSecondsToDate`**](https://zod.dev/codecs#epochsecondstodate)
- [**`epochMillisToDate`**](https://zod.dev/codecs#epochmillistodate)
- [**`jsonCodec`**](https://zod.dev/codecs#jsoncodec)
- [**`utf8ToBytes`**](https://zod.dev/codecs#utf8tobytes)
- [**`bytesToUtf8`**](https://zod.dev/codecs#bytestoutf8)
- [**`base64ToBytes`**](https://zod.dev/codecs#base64tobytes)
- [**`base64urlToBytes`**](https://zod.dev/codecs#base64urltobytes)
- [**`hexToBytes`**](https://zod.dev/codecs#hextobytes)
- [**`stringToURL`**](https://zod.dev/codecs#stringtourl)
- [**`stringToHttpURL`**](https://zod.dev/codecs#stringtohttpurl)
- [**`uriComponent`**](https://zod.dev/codecs#uricomponent)
- [**`stringToBoolean`**](https://zod.dev/codecs#stringtoboolean)

## Конвейеры

Схемы можно объединять в цепочки — «конвейеры» (pipes). Конвейеры в первую очередь полезны в сочетании с [преобразованиями](#transforms).

**Zod**

```ts
const stringToLength = z.string().pipe(z.transform(val => val.length));

stringToLength.parse("hello"); // => 5
```

**Zod Mini**

```ts
const stringToLength = z.pipe(z.string(), z.transform(val => val.length));

z.parse(stringToLength, "hello"); // => 5
```

### `z.input()` и `z.output()`

Runtime-аналоги типовых `z.input<T>` / `z.output<T>`: они заменяют каждый конвейер в схеме на его входную или выходную сторону. Полезны для доступа к [кодекам](https://zod.dev/codecs), вложенным в объекты, records или maps, где `.in` / `.out` не справляются.

```ts
const Event = z.object({ name: z.string(), at: stringToDate });

z.input(Event).parse({ name: "launch", at: "2024-01-01T00:00:00Z" }); // ✅
z.output(Event).parse({ name: "launch", at: new Date() });            // ✅
```

Только у кодеков есть две настоящие стороны. `z.output()` для одностороннего [преобразования](#transforms) возвращает само преобразование, которое ничего не валидирует; `z.input()` для `z.preprocess()` возвращает схему, в которую передаёт данные препроцессор.

Сохранённое значение обёртки сохраняется только на той стороне, к которой оно относится, поэтому при кодеке внутри `z.input()` отбрасывает `.default()` или `.catch()`, а `z.output()` отбрасывает `.prefault()`.

## Преобразования

> **Примечание** — Для двунаправленных преобразований используйте [кодеки](https://zod.dev/codecs).

Преобразования (transforms) — это особый вид схем, выполняющий одностороннее преобразование. Вместо валидации входных данных они принимают что угодно и выполняют над данными некоторое преобразование. Чтобы определить преобразование:

**Zod**

```ts
const castToString = z.transform((val) => String(val));

castToString.parse("asdf"); // => "asdf"
castToString.parse(123); // => "123"
castToString.parse(true); // => "true"
```

**Zod Mini**

```ts
const castToString = z.transform((val) => String(val));

z.parse(castToString, "asdf"); // => "asdf"
z.parse(castToString, 123); // => "123"
z.parse(castToString, true); // => "true"
```

> **Важно.** Функции преобразования никогда не должны выбрасывать исключения. Брошенные ими ошибки не перехватываются Zod.

Чтобы выполнить логику валидации внутри преобразования, используйте `ctx`. Чтобы сообщить о проблеме валидации, добавьте новую проблему в `ctx.issues` (аналогично API [`.check()`](https://zod.dev/api#check)).

```ts
const coercedInt = z.transform((val, ctx) => {
  try {
    const parsed = Number.parseInt(String(val));
    return parsed;
  } catch (e) {
    ctx.issues.push({
      code: "custom",
      message: "Not a number",
      input: val,
    });

    // this is a special constant with type `never`
    // returning it lets you exit the transform without impacting the inferred return type
    return z.NEVER;
  }
});
```

Чаще всего преобразования используются вместе с [конвейерами](#pipes). Это сочетание полезно, когда нужно выполнить начальную валидацию, а затем преобразовать разобранные данные в другую форму.

**Zod**

```ts
const stringToLength = z.string().pipe(z.transform(val => val.length));

stringToLength.parse("hello"); // => 5
```

**Zod Mini**

```ts
const stringToLength = z.pipe(z.string(), z.transform(val => val.length));

z.parse(stringToLength, "hello"); // => 5
```

### `.transform()`

Передача некоторой схемы в преобразование — распространённый приём, поэтому Zod предоставляет удобный метод `.transform()`.

**Zod**

```ts
const stringToLength = z.string().transform(val => val.length); 
```

**Zod Mini**

```ts
// no equivalent
```

Преобразования также могут быть асинхронными:

**Zod**

```ts
const idToUser = z
  .string()
  .transform(async (id) => {
    // fetch user from database
    return db.getUserById(id); 
  });

const user = await idToUser.parseAsync("abc123");
```

**Zod Mini**

```ts
const idToUser = z.pipe(
  z.string(),
  z.transform(async (id) => {
    // fetch user from database
    return db.getUserById(id); 
  }));

const user = await idToUser.parse("abc123");
```

> **Примечание.** Если вы используете асинхронные преобразования, при разборе данных необходимо применять `.parseAsync` или `.safeParseAsync`! Иначе Zod выбросит ошибку.

### `.preprocess()`

Передача преобразования в другую схему — ещё один распространённый приём, поэтому Zod предоставляет удобную функцию `z.preprocess()`.

```ts
const coercedInt = z.preprocess((val) => {
  if (typeof val === "string") {
    return Number.parseInt(val);
  }
  return val;
}, z.int());
```

По умолчанию входной тип схемы `z.preprocess()` — `unknown`, поскольку предполагается, что препроцессор обрабатывает произвольный ввод. Чтобы сузить входной тип, укажите тип параметра препроцессора напрямую:

```ts
const trimmed = z.preprocess(
  (val: string | null | undefined) => val?.trim() ?? "",
  z.string()
);

type Input = z.input<typeof trimmed>;  // string | null | undefined
type Output = z.output<typeof trimmed>; // string
```

Это полезно при интеграции с библиотеками вроде `react-hook-form`, которые выводят тип значения формы из `z.input<>`.

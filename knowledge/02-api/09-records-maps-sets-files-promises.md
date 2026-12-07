---
title: "Records, Map, Set, File, Promise и instanceof"
description: "Схемы словарей, коллекций, файлов, промисов и проверки через instanceof."
source: "https://zod.dev/api#records"
category: "api"
tags:
  - zod
  - api
  - records
  - maps
  - sets
  - files
  - promises
---

## Словари (Records)

Схемы словарей (record) используются для валидации типов вроде `Record<string, string>`.

### `z.record`

```ts
const IdCache = z.record(z.string(), z.string());
type IdCache = z.infer<typeof IdCache>; // Record<string, string>

IdCache.parse({
  carlotta: "77d2586b-9e8e-4ecf-8b21-ea7e0530eadd",
  jimmie: "77d2586b-9e8e-4ecf-8b21-ea7e0530eadd",
});
```

Схема ключа может быть любой схемой Zod, совместимой с типом `string | number | symbol`.

```ts
const Keys = z.union([z.string(), z.number(), z.symbol()]);
const AnyObject = z.record(Keys, z.unknown());
// Record<string | number | symbol, unknown>
```

Чтобы создать схему объекта с ключами, заданными через enum:

```ts
const Keys = z.enum(["id", "name", "email"]);
const Person = z.record(Keys, z.string());
// { id: string; name: string; email: string }
```

Zod поддерживает числовые ключи в словарях так, что это близко повторяет поведение самого TypeScript. Схема `number`, использованная как ключ словаря, проверяет, что ключ является допустимой «числовой строкой». Дополнительные числовые ограничения (min, max, step и т. д.) также будут проверяться.

```ts
const numberKeys = z.record(z.number(), z.string());
numberKeys.parse({ 
  1: "one", // ✅
  2: "two", // ✅
  "1.5": "one", // ✅
  "-3": "two", // ✅
  abc: "one" // ❌
});

// further validation is also supported
const intKeys = z.record(z.int().step(1).min(0).max(10), z.string());
intKeys.parse({ 
  0: "zero", // ✅
  1: "one", // ✅
  2: "two", // ✅
  12: "twelve", // ❌
  abc: "one" // ❌
});
```

Схема значения, которая может подставить значение для отсутствующего ключа — `.default()`, `.prefault()`, `.optional()` — делает этот ключ необязательным на входе, так же как это происходит внутри `z.object()`:

```ts
const Person = z.record(z.enum(["id", "name"]), z.string().default(""));

type Input = z.input<typeof Person>; // { id?: string; name?: string }
type Output = z.output<typeof Person>; // { id: string; name: string }
```

### `z.partialRecord`

> **Примечание.** Если передать `z.enum` первым аргументом в `z.record()`, Zod будет исчерпывающе проверять, что все значения enum присутствуют во входных данных в качестве ключей. Это поведение согласуется с TypeScript:
>
> ```ts
> type MyRecord = Record<"a" | "b", string>;
> const myRecord: MyRecord = { a: "foo", b: "bar" }; // ✅
> const myRecord: MyRecord = { a: "foo" }; // ❌ missing required key `b`
> ```
>
> Для частичных наборов ключей используйте `z.partialRecord()`.

Если вам нужен *частичный* тип словаря, используйте `z.partialRecord()`. Он пропускает специальные проверки исчерпываемости, которые Zod обычно выполняет для схем ключей `z.enum()` и `z.literal()`.

```ts
const Keys = z.enum(["id", "name", "email"]).or(z.never()); 
const Person = z.partialRecord(Keys, z.string());
// { id?: string; name?: string; email?: string }
```

### `z.looseRecord`

По умолчанию `z.record()` выдаёт ошибку на ключах, не соответствующих схеме ключа. Используйте `z.looseRecord()`, чтобы пропускать несоответствующие ключи без изменений. Это особенно полезно в сочетании с пересечениями (intersection) для описания нескольких свойств-шаблонов:

```ts
const schema = z
  .object({ name: z.string() })
  .and(z.looseRecord(z.string().regex(/_phone$/), z.e164()));

type schema = z.infer<typeof schema>;
// => { name: string } & Record<string, string>

schema.parse({ 
  name: "John",
  home_phone: "+12345678900",     // validated as phone number
  work_phone: "+12345678900",     // validated as phone number
});
```

## Map

```ts
const StringNumberMap = z.map(z.string(), z.number());
type StringNumberMap = z.infer<typeof StringNumberMap>; // Map<string, number>

const myMap: StringNumberMap = new Map();
myMap.set("one", 1);
myMap.set("two", 2);

StringNumberMap.parse(myMap);
```

Схемы Map можно дополнительно ограничить следующими служебными методами.

**Zod**

```ts
z.map(z.string(), z.number()).nonempty(); // must contain at least 1 item
z.map(z.string(), z.number()).min(5); // must contain 5 or more items
z.map(z.string(), z.number()).max(5); // must contain 5 or fewer items
z.map(z.string(), z.number()).size(5); // must contain 5 items exactly
```

**Zod Mini**

```ts
z.map(z.string(), z.number()).check(z.minSize(1)); // alias for .nonempty()
z.map(z.string(), z.number()).check(z.minSize(5)); // must contain 5 or more items
z.map(z.string(), z.number()).check(z.maxSize(5)); // must contain 5 or fewer items
z.map(z.string(), z.number()).check(z.size(5)); // must contain 5 items exactly
```

## Set

```ts
const NumberSet = z.set(z.number());
type NumberSet = z.infer<typeof NumberSet>; // Set<number>

const mySet: NumberSet = new Set();
mySet.add(1);
mySet.add(2);
NumberSet.parse(mySet);
```

Схемы Set можно дополнительно ограничить следующими служебными методами.

**Zod**

```ts
z.set(z.string()).nonempty(); // must contain at least 1 item
z.set(z.string()).min(5); // must contain 5 or more items
z.set(z.string()).max(5); // must contain 5 or fewer items
z.set(z.string()).size(5); // must contain 5 items exactly
```

**Zod Mini**

```ts
z.set(z.string()).check(z.minSize(1)); // alias for .nonempty()
z.set(z.string()).check(z.minSize(5)); // must contain 5 or more items
z.set(z.string()).check(z.maxSize(5)); // must contain 5 or fewer items
z.set(z.string()).check(z.size(5)); // must contain 5 items exactly
```

## Файлы (Files)

Для валидации экземпляров `File`:

**Zod**

```ts
const fileSchema = z.file();

fileSchema.min(10_000); // minimum .size (bytes)
fileSchema.max(1_000_000); // maximum .size (bytes)
fileSchema.mime("image/png"); // MIME type
fileSchema.mime(["image/png", "image/jpeg"]); // multiple MIME types
```

**Zod Mini**

```ts
const fileSchema = z.file();

fileSchema.check(z.minSize(10_000)); // minimum .size (bytes)
fileSchema.check(z.maxSize(1_000_000)); // maximum .size (bytes)
fileSchema.check(z.mime("image/png")); // MIME type
fileSchema.check(z.mime(["image/png", "image/jpeg"])); // multiple MIME types
```

## Промисы (Promises)

> **Важно.** **Устарело** — `z.promise()` устарел. Есть ничтожно мало корректных сценариев использования схемы `Promise`. Если вы подозреваете, что значение может быть `Promise`, просто дождитесь его через `await`, прежде чем разбирать его с помощью Zod.

### Документация `z.promise()`

```ts
const numberPromise = z.promise(z.number());
```

«Разбор» со схемами промисов работает немного иначе. Валидация происходит в две части:

1. Zod синхронно проверяет, что входные данные являются экземпляром Promise (то есть объектом с методами `.then` и `.catch`).
2. Zod использует `.then`, чтобы прикрепить дополнительный шаг валидации к существующему Promise. Вам придётся использовать `.catch` на возвращённом Promise, чтобы обработать ошибки валидации.

```ts
numberPromise.parse("tuna");
// ZodError: Non-Promise type: string

numberPromise.parse(Promise.resolve("tuna"));
// => Promise<number>

const test = async () => {
  await numberPromise.parse(Promise.resolve("tuna"));
  // ZodError: Non-number type: string

  await numberPromise.parse(Promise.resolve(3.14));
  // => 3.14
};
```

## Instanceof

Вы можете использовать `z.instanceof`, чтобы проверить, что входные данные являются экземпляром класса. Это полезно для валидации входных данных на соответствие классам, экспортируемым из сторонних библиотек.

```ts
class Test {
  name: string;
}

const TestSchema = z.instanceof(Test);

TestSchema.parse(new Test()); // ✅
TestSchema.parse("whatever"); // ❌
```

Это работает и со встроенными классами.

```ts
z.instanceof(RegExp);
z.instanceof(URL);
z.instanceof(Error);
```

Разбор возвращает ровно тот объект, который был передан. В отличие от `z.object()`, ничего не клонируется, поэтому прототип, неуказанные свойства и идентичность объекта сохраняются.

```ts
const url = new URL("https://example.com");

z.instanceof(URL).parse(url) === url; // true
```

### `z.property()`

Чтобы валидировать конкретное свойство экземпляра класса по схеме Zod:

```ts
const blobSchema = z.instanceof(URL).check(
  z.property("protocol", z.literal("https:", "Only HTTPS allowed"))
);

blobSchema.parse(new URL("https://example.com")); // ✅
blobSchema.parse(new URL("http://example.com")); // ❌
```

API `z.property()` работает с любым типом данных (но наиболее полезно в сочетании с `z.instanceof()`).

```ts
const blobSchema = z.string().check(
  z.property("length", z.number().min(10))
);

blobSchema.parse("hello there!"); // ✅
blobSchema.parse("hello."); // ❌
```

### `z.properties()`

Чтобы проверить сразу несколько свойств:

**Zod**

```ts
const okResponse = z.instanceof(Response).check(
  ...z.properties({
    status: z.number().min(200).max(299),
    redirected: z.literal(false),
  })
);

okResponse.parse(new Response("ok")); // ✅
okResponse.parse(new Response("", { status: 404 })); // ❌ status
```

**Zod Mini**

```ts
const okResponse = z.instanceof(Response).check(
  ...z.properties({
    status: z.number().check(z.minimum(200), z.maximum(299)),
    redirected: z.literal(false),
  })
);

okResponse.parse(new Response("ok")); // ✅
okResponse.parse(new Response("", { status: 404 })); // ❌ status
```

Каждое свойство проверяется на месте. Схемы в описании формы валидируются, но их результаты отбрасываются, поэтому преобразование (transform) или значение по умолчанию никогда не меняют разобранное значение.

В Zod у `z.instanceof()` также есть метод `.properties()`. Он применяет ту же проверку и сужает выведенный тип:

```ts
const okResponse = z.instanceof(Response).properties({
  status: z.number().min(200).max(299),
  redirected: z.literal(false),
});

type OkResponse = z.infer<typeof okResponse>;
// => Response & { status: number; redirected: false }
```

---
title: "Объединения и пересечения"
description: "Обычные, исключающие и дискриминированные объединения, а также пересечения схем."
source: "https://zod.dev/api#unions"
category: "api"
tags:
  - zod
  - api
  - unions
  - xor
  - discriminated-union
  - intersections
---

## Объединения (unions)

Типы-объединения (`A | B`) представляют логическое «ИЛИ». Схемы объединений Zod проверяют входные данные на соответствие каждому варианту по порядку. Возвращается первое значение, которое успешно прошло валидацию.

```ts
const stringOrNumber = z.union([z.string(), z.number()]);
// string | number

stringOrNumber.parse("foo"); // passes
stringOrNumber.parse(14); // passes
```

Чтобы извлечь внутренние схемы вариантов:

**Zod**

```ts
stringOrNumber.options; // [ZodString, ZodNumber]
```

**Zod Mini**

```ts
stringOrNumber.def.options; // [ZodString, ZodNumber]
```

## Исключающие объединения (XOR)

Исключающее объединение (exclusive union, XOR) — это объединение, в котором должен совпасть ровно один вариант. В отличие от обычных объединений, которые успешно проходят, когда совпадает любой вариант, `z.xor()` завершается ошибкой, если не совпал ни один вариант ИЛИ если совпало несколько вариантов.

```ts
const schema = z.xor([z.string(), z.number()]);

schema.parse("hello"); // ✅ passes
schema.parse(42);      // ✅ passes
schema.parse(true);    // ❌ fails (zero matches)
```

Это полезно, когда нужно обеспечить взаимную исключительность вариантов:

```ts
// Validate that exactly ONE of these matches
const payment = z.xor([
  z.object({ type: z.literal("card"), cardNumber: z.string() }),
  z.object({ type: z.literal("bank"), accountNumber: z.string() }),
]);

payment.parse({ type: "card", cardNumber: "1234" }); // ✅ passes
```

Если входные данные могут совпасть с несколькими вариантами, `z.xor()` завершится ошибкой. У возникшего элемента ошибки (issue) будет `inclusive: false` и массив `matches` с индексами совпавших вариантов:

```ts
const overlapping = z.xor([z.string(), z.any()]);
overlapping.parse("hello"); // ❌ fails (matches both string and any)
// ZodError: Invalid input: more than one option matched
```

Варианты-объекты перекрываются чаще, чем можно ожидать, поскольку `z.object()` отбрасывает неизвестные ключи, а не отклоняет их. Ниже входные данные с обоими ключами совпадают с *обоими* вариантами — первый отбрасывает `version`, второй сохраняет его. Используйте `z.strictObject()` (или `.strict()`) для более узкого варианта, чтобы сделать ветви взаимно исключающими:

```ts
const name = z.object({ name: z.string() });
const version = name.extend({ version: z.string() });

z.xor([name, version]).parse({ name: "zod", version: "4" });           // ❌ fails (matches both)
z.xor([name.strict(), version]).parse({ name: "zod", version: "4" });  // ✅ passes
```

## Дискриминированные объединения

[Дискриминированное объединение](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions) — это особый вид объединения, в котором а) все варианты являются схемами объектов, которые б) имеют общий конкретный ключ («дискриминатор», discriminator). По значению ключа-дискриминатора TypeScript может «сузить» (narrow) сигнатуру типа так, как вы и ожидаете.

```ts
type MyResult =
  | { status: "success"; data: string }
  | { status: "failed"; error: string };

function handleResult(result: MyResult){
  if(result.status === "success"){
    result.data; // string
  } else {
    result.error; // string
  }
}
```

Это можно представить с помощью обычного `z.union()`. Но обычные объединения *наивны* — они проверяют входные данные на соответствие каждому варианту по порядку и возвращают первый подходящий. Для больших объединений это может быть медленно.

Поэтому Zod предоставляет API `z.discriminatedUnion()`, который использует *ключ-дискриминатор* (discriminator key), чтобы сделать разбор более эффективным.

```ts
const MyResult = z.discriminatedUnion("status", [
  z.object({ status: z.literal("success"), data: z.string() }),
  z.object({ status: z.literal("failed"), error: z.string() }),
]);
```

Каждый вариант должен быть *схемой объекта*, свойство-дискриминатор которого (`status` в примере выше) соответствует некоторому литеральному значению или набору значений, обычно `z.enum()`, `z.literal()`, `z.null()` или `z.undefined()`.

#### Вложенные дискриминированные объединения

Для сложных сценариев дискриминированные объединения можно вкладывать. Zod определит оптимальную стратегию разбора, чтобы задействовать дискриминаторы на каждом уровне.

```ts
const BaseError = { status: z.literal("failed"), message: z.string() };
const MyErrors = z.discriminatedUnion("code", [
  z.object({ ...BaseError, code: z.literal(400) }),
  z.object({ ...BaseError, code: z.literal(401) }),
  z.object({ ...BaseError, code: z.literal(500) }),
]);

const MyResult = z.discriminatedUnion("status", [
  z.object({ status: z.literal("success"), data: z.string() }),
  MyErrors
]);
```

### `z.getDiscriminatedOption()`

Получает один вариант по значению его дискриминатора. Значение должно быть одним из объявленных в объединении; любое другое приведёт к ошибке TypeScript.

```ts
const Success = z.object({ status: z.literal("success"), data: z.string() });
const Failed = z.object({ status: z.literal("failed"), error: z.string() });
const MyResult = z.discriminatedUnion("status", [Success, Failed]);

z.getDiscriminatedOption(MyResult, "success"); // typeof Success
z.getDiscriminatedOption(MyResult, "pending"); // ❌ not a declared discriminator
```

Вариант возвращается как есть, поэтому `.shape` и другие методы объекта продолжают работать.

Если несколько вариантов допускают отсутствующий дискриминатор, поиск по `undefined` выбрасывает ошибку неоднозначности. Их уникальные явные теги остаются доступными для получения.

## Пересечения (intersections)

Типы-пересечения (`A & B`) представляют логическое «И».

```ts
const a = z.union([z.number(), z.string()]);
const b = z.union([z.number(), z.boolean()]);
const c = z.intersection(a, b);

type c = z.infer<typeof c>; // => number
```

Это может быть полезно для пересечения двух типов объектов.

```ts
const Person = z.object({ name: z.string() });
type Person = z.infer<typeof Person>;

const Employee = z.object({ role: z.string() });
type Employee = z.infer<typeof Employee>;

const EmployedPerson = z.intersection(Person, Employee);
type EmployedPerson = z.infer<typeof EmployedPerson>;
// Person & Employee
```

> **Важно.** При объединении схем объектов предпочитайте [`A.extend(B)`](https://zod.dev/api#extend) вместо пересечений. Использование `.extend()` даёт новую схему объекта, тогда как `z.intersection(A, B)` возвращает экземпляр `ZodIntersection`, у которого нет распространённых методов объекта, таких как `pick` и `omit`.

---
title: "Функции, custom и apply"
description: "Схемы функций с типизированными аргументами и возвращаемым значением, кастомные схемы и вспомогательный метод apply."
source: "https://zod.dev/api#functions"
category: "api"
tags:
  - zod
  - api
  - functions
  - custom
  - apply
---

## Функции

Zod предоставляет утилиту `z.function()` для определения функций с валидацией через Zod. Так вы можете не смешивать код валидации с бизнес-логикой.

```ts
const MyFunction = z.function({
  input: [z.string()], // parameters (must be an array or a ZodTuple)
  output: z.number()  // return type
});

type MyFunction = z.infer<typeof MyFunction>;
// (input: string) => number
```

Схемы функций имеют метод `.implement()`, который принимает функцию и возвращает новую функцию, автоматически валидирующую свои входные и выходные данные.

```ts
const computeTrimmedLength = MyFunction.implement((input) => {
  // TypeScript knows input is a string!
  return input.trim().length;
});

computeTrimmedLength("sandwich"); // => 8
computeTrimmedLength(" asdf "); // => 4
```

Эта функция выбросит `ZodError`, если входные данные неверны:

```ts
computeTrimmedLength(42); // throws ZodError
```

Если вас интересует только валидация входных данных, поле `output` можно опустить.

```ts
const MyFunction = z.function({
  input: [z.string()], // parameters (must be an array or a ZodTuple)
});

const computeTrimmedLength = MyFunction.implement((input) => input.trim.length);
```

Используйте метод `.implementAsync()` для создания асинхронной функции.

```ts
const computeTrimmedLengthAsync = MyFunction.implementAsync(
  async (input) => input.trim().length
);

computeTrimmedLengthAsync("sandwich"); // => Promise<8>
```

## Custom

Вы можете создать схему Zod для любого типа TypeScript с помощью `z.custom()`. Это полезно для валидации типов из сторонних библиотек или любых других типов, не покрытых встроенными схемами. Для экземпляров классов предпочитайте [`z.instanceof()`](https://zod.dev/api#instanceof); для типов шаблонных литералов предпочитайте [`z.templateLiteral()`](https://zod.dev/api#template-literals).

```ts
import { Decimal } from "decimal.js";

const decimalSchema = z.custom<Decimal>((val) => Decimal.isDecimal(val));

decimalSchema.parse(new Decimal("1.5")); // passes
decimalSchema.parse("1.5");              // throws
```

Если вы не передаёте функцию валидации, Zod разрешит любое значение. Это может быть опасно!

```ts
z.custom<{ arg: string }>(); // performs no validation
```

Вы можете настроить сообщение об ошибке и другие параметры, передав второй аргумент. Этот параметр работает так же, как параметр params у [`.refine`](https://zod.dev/api#refine).

```ts
z.custom<...>((val) => ..., "custom error message");
```

## Apply

Используйте `.apply()`, чтобы встроить внешние функции в цепочку методов Zod:

**Zod**

```ts
function setCommonNumberChecks<T extends z.ZodNumber>(schema: T) {
  return schema
    .min(0)
    .max(100);
}

const schema = z.number()
  .apply(setCommonNumberChecks)
  .nullable();

schema.parse(0);  // => 0
schema.parse(-1); // ❌ throws
schema.parse(101); // ❌ throws
schema.parse(null); // => null
```

**Zod Mini**

```ts
function setCommonNumberChecks<T extends z.ZodMiniNumber>(schema: T) {
  return schema.check(
    z.minimum(0), z.maximum(100)
  );
}

const schema = z.nullable(
  z.number().apply(setCommonNumberChecks)
);

z.parse(schema, 0);   // => 0
z.parse(schema, -1);  // ❌ throws
z.parse(schema, 101); // ❌ throws
z.parse(schema, null); // => null
```

Дополнительные аргументы передаются в функцию:

```ts
function withDefault<T extends z.ZodType>(schema: T, value: z.output<T>) {
  return schema.nullish().transform((val) => val ?? value);
}

const schema = z.string().apply(withDefault, "anonymous");

schema.parse(undefined); // => "anonymous"
schema.parse("sandwich"); // => "sandwich"
```

---
title: "Массивы и кортежи"
description: "Схемы массивов и кортежей в Zod, включая ограничения длины и rest-элементы."
source: "https://zod.dev/api#arrays"
category: "api"
tags:
  - zod
  - api
  - arrays
  - tuples
---

## Массивы

Чтобы определить схему массива (array schema):

**Zod**

```ts
const stringArray = z.array(z.string()); // or z.string().array()
```

**Zod Mini**

```ts
const stringArray = z.array(z.string());
```

Чтобы получить доступ к внутренней схеме элемента массива.

**Zod**

```ts
stringArray.unwrap(); // => string schema
```

**Zod Mini**

```ts
stringArray.def.element; // => string schema
```

Zod реализует ряд валидаций, специфичных для массивов:

**Zod**

```ts
z.array(z.string()).nonempty(); // must contain at least 1 item
z.array(z.string()).min(5); // must contain 5 or more items
z.array(z.string()).max(5); // must contain 5 or fewer items
z.array(z.string()).length(5); // must contain 5 items exactly
```

**Zod Mini**

```ts
z.array(z.string()).check(z.minLength(1)); // alias for .nonempty()
z.array(z.string()).check(z.minLength(5)); // must contain 5 or more items
z.array(z.string()).check(z.maxLength(5)); // must contain 5 or fewer items
z.array(z.string()).check(z.length(5)); // must contain 5 items exactly
```

## Кортежи

В отличие от массивов, кортежи (tuples) — это, как правило, массивы фиксированной длины, которые задают разные схемы для каждого индекса.

```ts
const MyTuple = z.tuple([
  z.string(),
  z.number(),
  z.boolean()
]);

type MyTuple = z.infer<typeof MyTuple>;
// [string, number, boolean]
```

Чтобы добавить вариативный («rest») аргумент:

```ts
const variadicTuple = z.tuple([z.string()], z.number());
// => [string, ...number[]];
```

Чтобы сделать каждый элемент необязательным:

**Zod**

```ts zod
const PartialTuple = z.tuple([z.string(), z.number()]).partial();
// => [(string | undefined)?, (number | undefined)?]

z.tuple([z.string()], z.number()).partial();
// => [(string | undefined)?, ...number[]]
```

**Zod Mini**

```ts
const PartialTuple = z.partial(z.tuple([z.string(), z.number()]));
// => [(string | undefined)?, (number | undefined)?]

z.partial(z.tuple([z.string()], z.number()));
// => [(string | undefined)?, ...number[]]
```

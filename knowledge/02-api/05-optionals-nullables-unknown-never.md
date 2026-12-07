---
title: "Опциональные, nullable, nullish, unknown и never"
description: "Схемы для необязательных, nullable и nullish значений, а также типы unknown и never."
source: "https://zod.dev/api#optionals"
category: "api"
tags:
  - zod
  - api
  - optional
  - nullable
  - unknown
  - never
---

## Опциональные схемы (Optionals)

Чтобы сделать схему *опциональной* (то есть допускающей входные значения `undefined`):

**Zod**

```ts
z.optional(z.literal("yoda")); // or z.literal("yoda").optional()
```

**Zod Mini**

```ts
z.optional(z.literal("yoda"));
```

Возвращается экземпляр `ZodOptional`, который оборачивает исходную схему. Чтобы извлечь внутреннюю схему:

**Zod**

```ts
optionalYoda.unwrap(); // ZodLiteral<"yoda">
```

**Zod Mini**

```ts
optionalYoda.def.innerType; // ZodMiniLiteral<"yoda">
```

> **Примечание.** **Точные опциональные поля (exact optionals)** — чтобы разрешить отсутствие ключа, но при этом не разрешать явный `undefined`, используйте `.exactOptional()` в соответствии с [`exactOptionalPropertyTypes`](https://www.typescriptlang.org/tsconfig/#exactOptionalPropertyTypes) в TypeScript.

**Zod**

```ts
const User = z.object({
  name: z.string().optional(),
  nick: z.string().exactOptional(),
});
// { name?: string | undefined; nick?: string }

User.parse({ name: undefined }); // ✅
User.parse({ nick: undefined }); // ❌
```

**Zod Mini**

```ts
const User = z.object({
  name: z.optional(z.string()),
  nick: z.exactOptional(z.string()),
});
// { name?: string | undefined; nick?: string }

z.parse(User, { name: undefined }); // ✅
z.parse(User, { nick: undefined }); // ❌
```

## Nullable

Чтобы сделать схему *nullable* (то есть допускающей входные значения `null`):

**Zod**

```ts
z.nullable(z.literal("yoda")); // or z.literal("yoda").nullable()
```

**Zod Mini**

```ts
const nullableYoda = z.nullable(z.literal("yoda"));
```

Возвращается экземпляр `ZodNullable`, который оборачивает исходную схему. Чтобы извлечь внутреннюю схему:

**Zod**

```ts
nullableYoda.unwrap(); // ZodLiteral<"yoda">
```

**Zod Mini**

```ts
nullableYoda.def.innerType; // ZodMiniLiteral<"yoda">
```

## Nullish

Чтобы сделать схему *nullish* (одновременно опциональной и nullable):

**Zod**

```ts
const nullishYoda = z.nullish(z.literal("yoda"));
```

**Zod Mini**

```ts
const nullishYoda = z.nullish(z.literal("yoda"));
```

О концепции [nullish](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-3-7.html#nullish-coalescing) подробнее см. в руководстве TypeScript.

## Unknown

Zod стремится один к одному повторять систему типов TypeScript. Поэтому Zod предоставляет API для представления следующих специальных типов:

```ts
// allows any values
z.any(); // inferred type: `any`
z.unknown(); // inferred type: `unknown`
```

Как свойства объекта, их ключи обязательны, что соответствует `{ a: any }` в TypeScript.

```ts
z.object({ a: z.any() }).parse({}); // ❌
z.object({ a: z.any() }).parse({ a: undefined }); // ✅
z.object({ a: z.any().optional() }).parse({}); // ✅
```

## Never

Ни одно значение не пройдёт валидацию.

```ts
z.never(); // inferred type: `never`
```

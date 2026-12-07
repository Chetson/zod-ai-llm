---
title: "Примитивы и литералы"
description: "Базовые примитивные типы Zod и литеральные значения."
source: "https://zod.dev/api#primitives"
category: "api"
tags:
  - zod
  - api
  - primitives
  - literals
---

Чтобы валидировать данные, сначала нужно определить *схему* (schema). Схемы представляют *типы* — от простых примитивных значений до сложных вложенных объектов и массивов.

## Примитивы

```ts
import * as z from "zod";

// primitive types
z.string();
z.number();
z.bigint();
z.boolean();
z.symbol();
z.undefined();
z.null();
```


### Приведение типов

Чтобы привести входные данные к нужному типу, используйте `z.coerce`:

```ts
z.coerce.string();    // String(input)
z.coerce.number();    // Number(input)
z.coerce.boolean();   // Boolean(input)
z.coerce.bigint();    // BigInt(input)
```

Варианты этих схем с приведением типов пытаются преобразовать входное значение к соответствующему типу.

```ts
const schema = z.coerce.string();

schema.parse("tuna");    // => "tuna"
schema.parse(42);        // => "42"
schema.parse(true);      // => "true"
schema.parse(null);      // => "null"
```

По умолчанию входной тип таких схем с приведением типов — `unknown`. Чтобы указать более конкретный входной тип, передайте параметр обобщения (generic):

```ts
const A = z.coerce.number();
type AInput = z.input<typeof A>; // => unknown

const B = z.coerce.number<number>();
type BInput = z.input<typeof B>; // => number
```

#### Как работает приведение типов в Zod

Zod приводит все входные значения с помощью встроенных конструкторов.

| Zod API                  | Приведение                 |
|--------------------------|----------------------------|
| `z.coerce.string()`      | `String(value)`            |
| `z.coerce.number()`      | `Number(value)`            |
| `z.coerce.boolean()`     | `Boolean(value)`           |
| `z.coerce.bigint()`      | `BigInt(value)`            |
| `z.coerce.date()`        | `new Date(value)`          |

Приведение к Boolean с помощью `z.coerce.boolean()` может работать не так, как вы ожидаете. Любое [truthy](https://developer.mozilla.org/en-US/docs/Glossary/Truthy)-значение приводится к `true`, а любое [falsy](https://developer.mozilla.org/en-US/docs/Glossary/Falsy)-значение — к `false`.

```ts
const schema = z.coerce.boolean(); // Boolean(input)

schema.parse("tuna"); // => true
schema.parse("true"); // => true
schema.parse("false"); // => true
schema.parse(1); // => true
schema.parse([]); // => true

schema.parse(0); // => false
schema.parse(""); // => false
schema.parse(undefined); // => false
schema.parse(null); // => false
```

Если нужен полный контроль над логикой приведения типов, рассмотрите [`z.transform()`](#transforms) или [`z.pipe()`](#pipes).

#### Настройка входного типа

По умолчанию _входной_ тип любой схемы `z.coerce` — `unknown`. В некоторых случаях предпочтительнее, чтобы входной тип был более конкретным. Вы можете указать входной тип с помощью параметра обобщения.

```ts
const regularCoerce = z.coerce.string();
type RegularInput = z.input<typeof regularCoerce>; // => unknown
type RegularOutput = z.output<typeof regularCoerce>; // => string

const customInput = z.coerce.string<string>();
type CustomInput = z.input<typeof customInput>; // => string
type CustomOutput = z.output<typeof customInput>; // => string
```



## Литералы

Литеральные схемы (literal schema) представляют [литеральный тип](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html#literal-types), например `"hello world"` или `5`.

```ts
const tuna = z.literal("tuna");
const twelve = z.literal(12);
const twobig = z.literal(2n);
const tru = z.literal(true);
```

Чтобы представить JavaScript-литералы `null` и `undefined`:

```ts
z.null();
z.undefined();
z.void(); // equivalent to z.undefined()
```

Чтобы разрешить несколько литеральных значений:

```ts
const colors = z.literal(["red", "green", "blue"]);

colors.parse("green"); // ✅
colors.parse("yellow"); // ❌
```

Чтобы извлечь набор допустимых значений из литеральной схемы:

**Zod**

```ts
colors.values; // => Set<"red" | "green" | "blue">
```

**Zod Mini**

```ts
// no equivalent
```

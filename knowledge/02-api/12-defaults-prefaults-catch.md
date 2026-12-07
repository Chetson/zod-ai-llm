---
title: "Значения по умолчанию, prefault и catch"
description: "Поведение default и prefault, а также перехват ошибок через catch."
source: "https://zod.dev/api#defaults"
category: "api"
tags:
  - zod
  - api
  - defaults
  - prefault
  - catch
---

## Значения по умолчанию (defaults)

Чтобы задать значение по умолчанию для схемы:

**Zod**

```ts
const defaultTuna = z.string().default("tuna");

defaultTuna.parse(undefined); // => "tuna"
```

**Zod Mini**

```ts
const defaultTuna = z._default(z.string(), "tuna");

defaultTuna.parse(undefined); // => "tuna"
```

В качестве альтернативы можно передать функцию, которая будет выполняться заново каждый раз, когда нужно сгенерировать значение по умолчанию:

**Zod**

```ts
const randomDefault = z.number().default(Math.random);

randomDefault.parse(undefined);    // => 0.4413456736055323
randomDefault.parse(undefined);    // => 0.1871840107401901
randomDefault.parse(undefined);    // => 0.7223408162401552
```

**Zod Mini**

```ts
const randomDefault = z._default(z.number(), Math.random);

z.parse(randomDefault, undefined); // => 0.4413456736055323
z.parse(randomDefault, undefined); // => 0.1871840107401901
z.parse(randomDefault, undefined); // => 0.7223408162401552
```

## Prefault-значения (prefaults)

В Zod установка *значения по умолчанию* (default) прерывает процесс разбора. Если на вход поступает `undefined`, значение по умолчанию возвращается сразу, без разбора. Поэтому значение по умолчанию должно быть совместимо с *выходным типом* (output type) схемы.

```ts
const schema = z.string().transform(val => val.length).default(0);
schema.parse(undefined); // => 0
```

Иногда полезно определить *prefault* — «значение по умолчанию до разбора» (pre-parse default). Если на вход поступает `undefined`, вместо него разбирается prefault-значение. Процесс разбора при этом *не* прерывается. Поэтому prefault-значение должно быть совместимо с *входным типом* (input type) схемы.

```ts
const schema = z.string().transform(val => val.length).prefault("tuna");
schema.parse(undefined); // => 4
```

Это также полезно, если вы хотите пропустить некоторое входное значение через изменяющие уточнения (mutating refinements).

```ts
const a = z.string().trim().toUpperCase().prefault("  tuna  ");
a.parse(undefined); // => "TUNA"

const b = z.string().trim().toUpperCase().default("  tuna  ");
b.parse(undefined); // => "  tuna  "
```

## Перехват ошибок (catch)

Используйте `.catch()`, чтобы задать резервное значение, которое будет возвращено в случае ошибки валидации:

**Zod**

```ts
const numberWithCatch = z.number().catch(42);

numberWithCatch.parse(5); // => 5
numberWithCatch.parse("tuna"); // => 42
```

**Zod Mini**

```ts
const numberWithCatch = z.catch(z.number(), 42);

numberWithCatch.parse(5); // => 5
numberWithCatch.parse("tuna"); // => 42
```

В качестве альтернативы можно передать функцию, которая будет выполняться заново каждый раз, когда нужно сгенерировать резервное значение.

**Zod**

```ts
const numberWithRandomCatch = z.number().catch((ctx) => {
  ctx.error; // the caught ZodError

  return Math.random();
});

numberWithRandomCatch.parse("sup"); // => 0.4413456736055323
numberWithRandomCatch.parse("sup"); // => 0.1871840107401901
numberWithRandomCatch.parse("sup"); // => 0.7223408162401552
```

**Zod Mini**

```ts
const numberWithRandomCatch = z.catch(z.number(), (ctx) => {
  ctx.value;   // the input value
  ctx.issues;  // the caught validation issue
  return Math.random();
});

z.parse(numberWithRandomCatch, "sup"); // => 0.4413456736055323
z.parse(numberWithRandomCatch, "sup"); // => 0.1871840107401901
z.parse(numberWithRandomCatch, "sup"); // => 0.7223408162401552
```

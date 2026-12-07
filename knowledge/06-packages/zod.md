---
title: "Пакет Zod"
description: "Флагманский пакет Zod: баланс удобства разработки и размера бандла."
source: "https://zod.dev/packages/zod"
category: "packages"
tags:
  - zod
  - packages
  - zod-classic
---

Пакет `zod/v4` — «флагманская» библиотека экосистемы Zod. В ней достигнут баланс между удобством разработки и размером бандла, идеальный для подавляющего большинства приложений.

> Если у вас необычно жёсткие ограничения по размеру бандла, рассмотрите [Zod Mini](https://zod.dev/packages/mini).

Zod стремится предоставить API схем, который взаимно однозначно отображается на систему типов TypeScript.

```ts
import * as z from "zod";

const schema = z.object({
  name: z.string(),
  age: z.number().int().positive(),
  email: z.email(),
});
```

API опирается на методы, чтобы обеспечить краткий, цепочечный (chainable) и удобный для автодополнения способ определения сложных типов.

```ts
z.string()
  .min(5)
  .max(10)
  .toLowerCase();
```

Все схемы наследуют базовый класс `z.ZodType`, который, в свою очередь, наследует `z.$ZodType` из [`zod/v4/core`](https://zod.dev/packages/core). Все экземпляры `ZodType` реализуют следующие методы:

```ts
import * as z from "zod";

const mySchema = z.string();

// parsing
mySchema.parse(data);
mySchema.safeParse(data);
mySchema.parseAsync(data);
mySchema.safeParseAsync(data);


// refinements
mySchema.refine(refinementFunc);
mySchema.superRefine(refinementFunc); // deprecated, use `.check()`
mySchema.overwrite(overwriteFunc);

// wrappers
mySchema.optional();
mySchema.nonoptional();
mySchema.nullable();
mySchema.nullish();
mySchema.default(defaultValue);
mySchema.array();
mySchema.or(otherSchema);
mySchema.transform(transformFunc);
mySchema.catch(catchValue);
mySchema.pipe(otherSchema);
mySchema.readonly();

// metadata and registries
mySchema.register(registry, metadata);
mySchema.describe(description);
mySchema.meta(metadata);

// utilities
mySchema.check(checkOrFunction);
mySchema.clone(def);
mySchema.brand<T>();
mySchema.isOptional(); // boolean
mySchema.isNullable(); // boolean
```

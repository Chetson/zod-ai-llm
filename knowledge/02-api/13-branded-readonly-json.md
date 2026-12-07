---
title: "Брендированные типы, readonly и JSON"
description: "Брендированные примитивы, read-only схемы и валидация JSON-значений."
source: "https://zod.dev/api#branded-types"
category: "api"
tags:
  - zod
  - api
  - branded
  - readonly
  - json
---

## Брендированные типы

Система типов TypeScript является [структурной](https://www.typescriptlang.org/docs/handbook/type-compatibility.html): два типа, эквивалентные по своей структуре, считаются одним и тем же типом.

```ts
type Cat = { name: string };
type Dog = { name: string };

const pluto: Dog = { name: "pluto" };
const simba: Cat = pluto; // works fine
```

В некоторых случаях бывает нужно сымитировать [номинальную типизацию](https://en.wikipedia.org/wiki/Nominal_type_system) внутри TypeScript. Это можно сделать с помощью *брендированных типов* (branded types), которые также называют «непрозрачными типами» (opaque types).

```ts
const Cat = z.object({ name: z.string() }).brand<"Cat">();
const Dog = z.object({ name: z.string() }).brand<"Dog">();

type Cat = z.infer<typeof Cat>; // { name: string } & z.$brand<"Cat">
type Dog = z.infer<typeof Dog>; // { name: string } & z.$brand<"Dog">

const pluto = Dog.parse({ name: "pluto" });
const simba: Cat = pluto; // ❌ not allowed
```

Под капотом это работает за счёт присоединения «бренда» к выводимому типу схемы.

```ts
const Cat = z.object({ name: z.string() }).brand<"Cat">();
type Cat = z.output<typeof Cat>; // { name: string } & z.$brand<"Cat">
```

Благодаря этому бренду обычные (небрендированные) структуры данных нельзя присвоить выведенному типу. Чтобы получить брендированные данные, нужно разобрать (parse) какие-либо данные с помощью этой схемы.

> Обратите внимание: брендированные типы не влияют на результат выполнения `.parse`. Это конструкция, существующая только на уровне статических типов.

По умолчанию брендируется только *выходной тип* (output type).

```ts
const USD = z.string().brand<"USD">();

type USDOutput = z.output<typeof USD>; // string & z.$brand<"USD">
type USDInput = z.input<typeof USD>; // string
```

Чтобы настроить это, передайте второй generic-параметр в `.brand()`, указав направление брендирования.

```ts
// requires Zod 4.2+
z.string().brand<"Cat", "out">(); // output is branded (default)
z.string().brand<"Cat", "in">(); // input is branded
z.string().brand<"Cat", "inout">(); // both are branded
```

## Readonly

Чтобы пометить схему как доступную только для чтения (readonly):

**Zod**

```ts
const ReadonlyUser = z.object({ name: z.string() }).readonly();
type ReadonlyUser = z.infer<typeof ReadonlyUser>;
// Readonly<{ name: string }>
```

**Zod Mini**

```ts
const ReadonlyUser = z.readonly(z.object({ name: z.string() }));
type ReadonlyUser = z.infer<typeof ReadonlyUser>;
// Readonly<{ name: string }>
```

Выведенный тип помечается как `readonly`. Учтите, что в TypeScript это влияет только на объекты, массивы, кортежи, `Set` и `Map`:

**Zod**

```ts
z.object({ name: z.string() }).readonly(); // { readonly name: string }
z.array(z.string()).readonly(); // readonly string[]
z.tuple([z.string(), z.number()]).readonly(); // readonly [string, number]
z.map(z.string(), z.date()).readonly(); // ReadonlyMap<string, Date>
z.set(z.string()).readonly(); // ReadonlySet<string>
```

**Zod Mini**

```ts
z.readonly(z.object({ name: z.string() })); // { readonly name: string }
z.readonly(z.array(z.string())); // readonly string[]
z.readonly(z.tuple([z.string(), z.number()])); // readonly [string, number]
z.readonly(z.map(z.string(), z.date())); // ReadonlyMap<string, Date>
z.readonly(z.set(z.string())); // ReadonlySet<string>
```

Входные данные разбираются как обычно, после чего результат замораживается с помощью [`Object.freeze()`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Object/freeze), чтобы предотвратить изменения.

**Zod**

```ts
const result = ReadonlyUser.parse({ name: "fido" });
result.name = "simba"; // throws TypeError
```

**Zod Mini**

```ts
const result = z.parse(ReadonlyUser, { name: "fido" });
result.name = "simba"; // throws TypeError
```

## JSON

Чтобы валидировать любое значение, кодируемое в JSON:

```ts
const jsonSchema = z.json();
```

Это удобный API, который возвращает следующую схему-объединение (union schema):

```ts
const jsonSchema = z.lazy(() => {
  return z.union([
    z.string(params), 
    z.number(), 
    z.boolean(), 
    z.null(), 
    z.array(jsonSchema), 
    z.record(z.string(), jsonSchema)
  ]);
});
```

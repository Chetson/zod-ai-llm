---
title: "Перечисления (enum) и stringbool"
description: "Схемы перечислений, методы exclude/extract и преобразование строк в булевы значения."
source: "https://zod.dev/api#enums"
category: "api"
tags:
  - zod
  - api
  - enums
  - stringbool
---

## Перечисления (enum)

Используйте `z.enum`, чтобы валидировать входные данные по фиксированному набору допустимых значений типа _string_.

```ts
const FishEnum = z.enum(["Salmon", "Tuna", "Trout"]);

FishEnum.parse("Salmon"); // => "Salmon"
FishEnum.parse("Swordfish"); // => ❌
```

> **Важно.** Будьте внимательны: если объявить массив строк как переменную, Zod не сможет корректно вывести точные значения каждого элемента.

```ts
const fish = ["Salmon", "Tuna", "Trout"];

const FishEnum = z.enum(fish);
type FishEnum = z.infer<typeof FishEnum>; // string
```

Чтобы исправить это, всегда передавайте массив напрямую в функцию `z.enum()` или используйте [`as const`](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-3-4.html#const-assertions).

```ts
const fish = ["Salmon", "Tuna", "Trout"] as const;

const FishEnum = z.enum(fish);
type FishEnum = z.infer<typeof FishEnum>; // "Salmon" | "Tuna" | "Trout"
```

Поддерживаются объектные литералы, подобные перечислениям (`{ [key: string]: string | number }`).

```ts
const Fish = {
  Salmon: 0,
  Tuna: 1
} as const

const FishEnum = z.enum(Fish)
FishEnum.parse(Fish.Salmon); // => ✅
FishEnum.parse(0); // => ✅
FishEnum.parse(2); // => ❌
```

Также можно передать TypeScript-перечисление (`enum`), объявленное извне.

```ts
enum Fish {
  Salmon = 0,
  Tuna = 1
}

const FishEnum = z.enum(Fish);
FishEnum.parse(Fish.Salmon); // => ✅
FishEnum.parse(0); // => ✅
FishEnum.parse(2); // => ❌
```

> **Примечание.** Для TypeScript-перечислений, объявленных извне, используйте `z.enum()`. API `z.nativeEnum()` устарел.
>
> Учтите, что использовать ключевое слово `enum` в TypeScript [не рекомендуется](https://www.totaltypescript.com/why-i-dont-like-typescript-enums).

```ts
enum Fish {
  Salmon = "Salmon",
  Tuna = "Tuna",
  Trout = "Trout",
}

const FishEnum = z.enum(Fish);
```

### `.enum`

Чтобы извлечь значения схемы в виде объекта, подобного перечислению:

**Zod**

```ts
const FishEnum = z.enum(["Salmon", "Tuna", "Trout"]);

FishEnum.enum;
// => { Salmon: "Salmon", Tuna: "Tuna", Trout: "Trout" }
```

**Zod Mini**

```ts
const FishEnum = z.enum(["Salmon", "Tuna", "Trout"]);

FishEnum.def.entries;
// => { Salmon: "Salmon", Tuna: "Tuna", Trout: "Trout" }
```

### `.exclude()`

Чтобы создать новую схему перечисления, исключив определённые значения:

**Zod**

```ts
const FishEnum = z.enum(["Salmon", "Tuna", "Trout"]);
const TunaOnly = FishEnum.exclude(["Salmon", "Trout"]);
```

**Zod Mini**

```ts
// no equivalent

```

### `.extract()`

Чтобы создать новую схему перечисления, выделив определённые значения:

**Zod**

```ts
const FishEnum = z.enum(["Salmon", "Tuna", "Trout"]);
const SalmonAndTroutOnly = FishEnum.extract(["Salmon", "Trout"]);
```

**Zod Mini**

```ts
// no equivalent

```

## Строковые булевы значения (stringbool)

> Появилось в `zod@4.0`.

В некоторых случаях (например, при разборе переменных окружения) полезно преобразовывать строковые «булевы» значения в обычное значение `boolean`. Для этого используйте `z.stringbool()`:

```ts
const strbool = z.stringbool();

strbool.parse("true")         // => true
strbool.parse("1")            // => true
strbool.parse("yes")          // => true
strbool.parse("on")           // => true
strbool.parse("y")            // => true
strbool.parse("enabled")      // => true

strbool.parse("false");       // => false
strbool.parse("0");           // => false
strbool.parse("no");          // => false
strbool.parse("off");         // => false
strbool.parse("n");           // => false
strbool.parse("disabled");    // => false

strbool.parse(/* anything else */); // ZodError<[{ code: "invalid_value" }]>
```

Чтобы настроить значения, считающиеся истинными и ложными:

```ts
// these are the defaults
z.stringbool({
  truthy: ["true", "1", "yes", "on", "y", "enabled"],
  falsy: ["false", "0", "no", "off", "n", "disabled"],
});
```

По умолчанию схема *нечувствительна к регистру*: все входные значения приводятся к нижнему регистру перед сравнением со значениями `truthy`/`falsy`. Чтобы сделать её чувствительной к регистру:

```ts
z.stringbool({
  case: "sensitive"
});
```

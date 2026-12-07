---
title: "Что нового в Zod 4.5"
description: "Обзор возможностей Zod 4.5: z.compile(), z.creditCard(), deepPartial, toZod, дискриминированные объединения, память и другое."
source: "https://zod.dev/blog/zod-4-5"
category: "blog"
tags:
  - zod
  - blog
  - zod-4-5
  - release
---

Zod 4.5 уже доступен.

```sh
npm install zod@latest
```

Кратко о главном:

- [`z.compile()`](https://zod.dev/blog/zod-4-5#zcompile) — флагманская возможность Zod 4.5
- [`z.creditCard()`](https://zod.dev/blog/zod-4-5#zcreditcard) — 12–19 цифр плюс контрольная сумма Луна
- [`z.deepPartial()`](https://zod.dev/blog/zod-4-5#zdeeppartial)/[`.exactPartial()`](https://zod.dev/blog/zod-4-5#exactpartial)
- [Сокращение памяти схем в 9 раз](https://zod.dev/blog/zod-4-5#9x-reduction-in-schema-memory-footprint)
- [Новые локали](https://zod.dev/error-customization#locales): бенгальский (`bn`), центральнокурдский (`ckb`), хинди (`hi`), каннада (`kn`), норвежский нюношк (`nn`), бразильский португальский (`pt-BR`), словацкий (`sk`), туркменский (`tk`)

## `z.compile()`

Теперь вы можете предварительно компилировать любую схему Zod с помощью `z.compile(schema)`. Это радикально ускоряет производительность разбора.

```ts
import * as z from "zod";

const Player = z.object({
  username: z.string(),
  bio: z.string(),
  xp: z.number(),
  // ...20 more properties...
});

const CompiledPlayer = z.compile(Player);
```

Скомпилированную схему можно использовать *точно так же*, как нескомпилированную. Никаких особых правил для скомпилированных схем нет. Они просто быстрее.

```ts
Player.parse({ ... });
CompiledPlayer.parse({ ... }); // ~9x faster
```

Для объектов, массивов и объединений это ускоряет разбор примерно в 3–9 раз. Более сложные схемы выигрывают больше, чем простые.

![Время на один разбор на общей оси в наносекундах: стандартный парсер показан серой полосой, а время скомпилированного варианта — синей полосой внутри неё: массив из 10 объектов 377 нс → 68 нс (5,5x), объект с 20 ключами 301 нс → 38 нс (7,8x), массив из 10 строк 241 нс → 33 нс (7,3x), объединение из 3 объектов 190 нс → 36 нс (5,3x), кортеж из 3 элементов 119 нс → 33 нс (3,6x), строгий объект с 5 ключами 117 нс → 32 нс (3,7x), дискриминированное объединение 92 нс → 27 нс (3,4x), объект с 5 ключами 76 нс → 28 нс (2,8x); до 7,8 раза быстрее в скомпилированном виде](https://zod.dev/blog/compile-speedup-light.svg)

*Время на один разбор по типам схем, стандартный парсер против скомпилированного — меньше значит лучше ([бенчмарк](https://github.com/colinhacks/zod/blob/main/packages/bench/compile-matrix.ts))*

Ниже приведены результаты бенчмарка Moltar, сравнивающие Zod (скомпилированный и нескомпилированный) с бенчмарком [**Moltar ParseSafe**](https://github.com/moltar/typescript-runtime-type-benchmarks).

![Столбчатая диаграмма операций в секунду на фикстуре бенчмарка moltar, категория parseSafe: Zod 4 скомпилированный 47,5 млн, typia 45,3 млн, Zod 4 11,6 млн, valibot 1,8 млн, effect 1,7 млн, Zod 3 1,2 млн, arktype 152 тыс., yup 121 тыс.](https://zod.dev/blog/moltar-light.svg)

*Пропускная способность на фикстуре бенчмарка moltar (parseSafe: возвращает новый объект с удалёнными неизвестными ключами) — больше значит лучше ([бенчмарк](https://github.com/moltar/typescript-runtime-type-benchmarks/pull/2329))*

А вот эквивалентные результаты для бенчмарка Moltar AssertLoose.

![Столбчатая диаграмма операций в секунду на фикстуре бенчмарка moltar, категория assertLoose: typia 74,9 млн, arktype 66,2 млн, Zod 4 скомпилированный 60,6 млн, Zod 4 6,5 млн, valibot 1,9 млн, effect 1,7 млн, Zod 3 1,2 млн, yup 124 тыс.](https://zod.dev/blog/moltar-assertLoose-light.svg)

*Пропускная способность на фикстуре бенчмарка moltar (assertLoose: возвращает булево значение, неизвестные ключи разрешены) — больше значит лучше ([бенчмарк](https://github.com/moltar/typescript-runtime-type-benchmarks/pull/2329))*

Весь набор тестов Zod прогоняется дважды — один раз обычным образом и ещё раз с глобально включённой автокомпиляцией — чтобы гарантировать полную идентичность поведения.

### Как это работает

Под капотом `z.compile()` один раз обходит всю схему и порождает гипероптимизированный фрагмент плоского JavaScript без циклов, который способен валидировать входные данные гораздо быстрее стандартного рантайм-валидатора. Этот фрагмент может выполняться через `new Function()` (по сути, более мощный `eval`) и служить валидатором быстрого пути. Схемы используют его для «быстрой проверки» корректности, а при ошибке валидации возвращаются к обычной рантайм-логике, чтобы предоставить детальную информацию об ошибке.

Возьмём простую схему `Point`:

```ts
const Point = z.object({
  x: z.number(),
  y: z.number()
});
```

Вот сгенерированный для неё фрагмент:

```ts
const isPoint = new Function("input", `
  if (typeof input !== "object" || input === null) return false;
  if (typeof input.x !== "number") return false;
  if (typeof input.y !== "number") return false;
  return true;
`);

isPoint({ x: 1, y: 2 }); // true
isPoint({ x: "1" });     // false
```

Для подавляющего большинства входных данных сгенерированная функция валидирует данные с помощью самой быстрой логики, которую может выразить JavaScript: прямолинейных проверок `typeof` и чтения свойств, без промежуточного интерпретатора. Когда она не может обработать входные данные, Zod откатывается к стандартному парсеру.

Вот функция, которую Zod генерирует для схемы `Player` выше:

```js
if (typeof input !== "object" || input === null || Array.isArray(input)) return INVALID;
const v0 = input["username"];
if (typeof v0 !== "string") return INVALID;
const v1 = input["bio"];
if (typeof v1 !== "string") return INVALID;
const v2 = input["xp"];
if (typeof v2 !== "number" || !Number.isFinite(v2)) return INVALID;
const v3 = { "username": v0, "bio": v1, "xp": v2 };
return v3;
```

Благодаря возможностям `new Function()` всё это происходит в процессе во время выполнения. Интегрировать что-либо в вашу систему сборки не требуется.

### `import "zod/compile"`

Чтобы скомпилировать каждую схему в приложении, один раз импортируйте `zod/compile` в начале вашей точки входа. Каждая схема, созданная после этого импорта, *автоматически компилируется* при первом использовании для разбора данных.

```ts
import "zod/compile"; // must come before modules that define schemas
import * as z from "zod";

const schema = z.object({ name: z.string() });
schema.parse({ name: "ok" }); // compiled on first parse
```

Это также работает как флаг CLI Node.js, который гарантирует, что импорт выполнится до того, как любой модуль определит схему:

```sh
node --import zod/compile app.js
```

Либо задайте `preload` в [`bunfig.toml`](https://bun.com/docs/runtime/bunfig#preload) или [`nub.jsonc`](https://nubjs.com/docs/config#preload).

```jsonc title="nub.jsonc"
{
  "preload": ["zod/compile"]
}
```

Все схемы получают выигрыш в разной степени, хотя сложные схемы объектов, кортежей и массивов выигрывают больше, чем простые валидаторы скаляров.

> **Примечание.** Читайте [документацию](https://zod.dev/compile) или полный технический разбор: [Introducing `z.compile()`](https://zod.dev/blog/introducing-z-compile)

## `z.creditCard()`

Новый строковый формат: 12–19 цифр, необязательно разделённых одиночными пробелами или дефисами, с корректной контрольной суммой Луна. ([#5931](https://github.com/colinhacks/zod/pull/5931))

```ts
z.creditCard().parse("4111 1111 1111 1111"); // ✅
z.creditCard().parse("4111 1111 1111 1112"); // ❌ bad checksum
```

## `z.deepPartial()`

Снова доступен в функциональной форме после того, как был удалён как метод в Zod 4. ([#5928](https://github.com/colinhacks/zod/pull/5928))

```ts
const Post = z.object({
  title: z.string(),
  author: z.object({ name: z.string(), email: z.string() }),
});

const PartialPost = z.deepPartial(Post);
type PartialPost = z.output<typeof PartialPost>;
// => { title?: string; author?: { name?: string; email?: string } }

PartialPost.parse({ author: {} }); // ✅
```

Результат по-прежнему является `ZodObject`, поэтому `.shape` и `.extend()` продолжают работать.

## `.exactPartial()`

Работает как `.partial()`, но оборачивает каждое поле в `z.exactOptional()` вместо `z.optional()`: ключи можно опускать, однако явный `undefined` отклоняется. Это соответствует `Partial<>` из TypeScript при включённом `exactOptionalPropertyTypes`. ([#6065](https://github.com/colinhacks/zod/pull/6065))

```ts
const Recipe = z.object({ title: z.string(), servings: z.number() });

const PartialRecipe = Recipe.exactPartial();
PartialRecipe.parse({});                    // ✅
PartialRecipe.parse({ title: undefined });  // ❌
```

В Zod Mini это функция верхнего уровня: `z.exactPartial(Recipe)`.

## `z.input()` / `z.output()`

Проецирует схему на её входную или выходную сторону. Полезно для независимой валидации двух половин кодека (codec). ([#5928](https://github.com/colinhacks/zod/pull/5928))

```ts
const isoDate = z.codec(z.iso.datetime(), z.date(), {
  decode: (s) => new Date(s),
  encode: (d) => d.toISOString(),
});

const Event = z.object({ name: z.string(), at: isoDate });

z.input(Event).parse({ name: "launch", at: "2024-01-01T00:00:00Z" }); // ✅
z.output(Event).parse({ name: "launch", at: new Date() });            // ✅
```

Для схем, не содержащих кодеки и конвейеры (pipe), это операция без эффекта.

## `z.toZod<T>()`

Утилита для определения схемы Zod, которая в точности соответствует статическому типу — часто написанному вручную или определённому извне. ([#5913](https://github.com/colinhacks/zod/pull/5913))

```ts
type Player = { username: string; xp: number };

const Player = z.toZod<Player>()(
  z.object({
    username: z.string(),
    xp: z.number(),
  })
);

Player.shape.username; // ZodString — the schema is returned unchanged
```

## `z.getDiscriminatedOption()`

Извлекает член дискриминированного объединения (discriminated union) по значению дискриминатора. ([#5947](https://github.com/colinhacks/zod/pull/5947))

```ts
const Fruit = z.object({ type: z.literal("fruit"), seeds: z.boolean() });
const Veg = z.object({ type: z.literal("vegetable"), leafy: z.boolean() });
const Produce = z.discriminatedUnion("type", [Fruit, Veg]);

z.getDiscriminatedOption(Produce, "fruit"); // typeof Fruit
z.getDiscriminatedOption(Produce, "meat");  // ❌ TypeScript error
```

## Циклические входные данные

Рекурсивные схемы Zod теперь поддерживают циклические данные. Из-за размера бандла в Zod Mini требуется явно зарегистрировать мемоизатор (memoizer). ([#6387](https://github.com/colinhacks/zod/pull/6387), [#6482](https://github.com/colinhacks/zod/pull/6482))

**Zod**

```ts
const Category = z.object({
  name: z.string(),
  get subcategories() {
    return z.array(Category);
  },
});

const input: any = { name: "root", subcategories: [] };
input.subcategories.push(input);

const result = Category.parse(input);
result.subcategories[0] === result; // true
```

**Zod Mini**

```ts
// register a memoizer before defining any schemas
z.config({ memoizer: z.memoizer() });

const result = Category.parse(input);
result.subcategories[0] === result; // true
```

## Сокращение памяти схем в 9 раз

В Zod 4.4 простейшая `z.string()` занимала 7,5 КБ в куче. В Zod 4.5 она занимает 784 байта.

![Память, удерживаемая одним экземпляром схемы, на общей оси в килобайтах: zod 4.4.3 показан серой полосой, а размер в 4.5 — синей полосой внутри неё: объект с 10 ключами 82,0 КБ → 11,0 КБ (7,4x), объединение 17,5 КБ → 2,13 КБ (8,3x), z.string().min(1) 16,7 КБ → 3,37 КБ (5,0x), запись (record) 16,4 КБ → 2,64 КБ (6,2x), z.string().optional() 12,6 КБ → 1,50 КБ (8,4x), массив строк 11,2 КБ → 1,93 КБ (5,8x), z.string() 7,53 КБ → 784 б (9,8x), z.number() 4,44 КБ → 706 б (6,4x); до 9,8 раза меньше памяти, чем в 4.4.3](https://zod.dev/blog/memory-light.svg)

*Удерживаемая память на экземпляр схемы, Zod 4.4.3 против 4.5 ([бенчмарк](https://github.com/colinhacks/zod/blob/main/packages/bench/memory/schema-footprint.ts))*

В Zod 4.4 и более ранних версиях все методы схемы автоматически привязывались к самому экземпляру. Это позволяло пользователям вытаскивать методы из схем без проблем, связанных с привязкой `this`.

```ts
const { parse } = z.string();

parse("some data");
```

Следствием этого было то, что каждый привязанный метод занимал место в куче; реализации методов не разделялись между всеми экземплярами через `prototype`, как можно было бы ожидать. В Zod 4.5 реализован паттерн мемоизации методов, который избегает выделения привязанных методов до момента фактического обращения к ним.

> **Примечание.** Читайте подробный разбор: [Reducing Zod's memory footprint by an order of magnitude](https://zod.dev/blog/reducing-memory-footprint)

## Более быстрые ошибки

`.parse()`/`.safeParse()` в Zod создают экземпляр JavaScript `Error`, который захватывает трассировку стека. В случае ошибок валидации это часто намного медленнее, чем сама логика разбора. При использовании `.safeParse()` Zod больше не захватывает эту трассировку стека, что ускоряет разбор по пути ошибки примерно в 7,5 раза. ([#6316](https://github.com/colinhacks/zod/pull/6316), [#6450](https://github.com/colinhacks/zod/pull/6450))

```ts
const result = Player.safeParse({ username: 42, bio: "hello", xp: 12 });
result.success; // false — ~7.5x faster than Zod 4.4
```

![Столбчатая диаграмма времени на один неудачный safeParse: zod 4.4 — 6,3 микросекунды, zod 4.5 — 840 наносекунд, что в 7,6 раза быстрее](https://zod.dev/blog/fail-light.svg)

*Схема Player ([бенчмарк](https://github.com/colinhacks/zod/blob/main/packages/bench/failing-safeparse.ts))*

## Символьные ключи в `z.object()`

Форма (shape) теперь может объявлять символьный ключ. TypeScript отслеживает его: `const`-символ выводится как `unique symbol`, поэтому `z.infer` делает ключ обязательным и проверяет тип его значения. Необъявленные символьные ключи по-прежнему игнорируются. ([#6448](https://github.com/colinhacks/zod/pull/6448))

```ts
const TAG = Symbol("tag");
const schema = z.object({ name: z.string(), [TAG]: z.number() });

schema.parse({ name: "alice", [TAG]: 42 }); // ✅ { name: "alice", [TAG]: 42 }
schema.safeParse({ name: "alice" });        // ❌ the symbol key is required
```

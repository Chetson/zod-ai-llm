---
title: "Что нового в Zod 4.6"
description: "Обзор Zod 4.6: validate(), z.properties(), fromJSONSchema(), z.iban(), withParser(), локализация и оптимизации."
source: "https://zod.dev/blog/zod-4-6"
category: "blog"
tags:
  - zod
  - blog
  - zod-4-6
  - release
---

Zod 4.6 теперь доступен.

```sh
npm install zod@latest
```

Коротко о главном:

- [`.validate()`](https://zod.dev/blog/zod-4-6#validate) — проверяет валидность входных данных, не строя результат (до 35 раз быстрее, чем `.safeParse().success`, на скомпилированной схеме)
- [`z.instanceof().properties()`](https://zod.dev/blog/zod-4-6#zproperties) — валидирует свойства экземпляра
- [`fromJSONSchema()`](https://zod.dev/blog/zod-4-6#fromjsonschema) — поддерживает шесть ключевых слов валидации, которые раньше игнорировались
- [`z.iban()`](https://zod.dev/blog/zod-4-6#ziban) — IBAN в электронном формате плюс контрольная сумма по модулю 97
- [Таджикская локаль](https://zod.dev/blog/zod-4-6#tajik-locale) — `z.locales.tg()`, в 4.6.1
- [`z.withParser()`](https://zod.dev/blog/zod-4-6#zwithparser) — устанавливает парсер, сгенерированный в другом месте, для окружений без `new Function`
- [Более быстрый CommonJS](https://zod.dev/blog/zod-4-6#faster-commonjs) — убирает геттер с каждого экспорта (примерно в 3 раза быстрее `z.validate()` под `require`)
- [Более быстрое отклонение в `z.url()`](https://zod.dev/blog/zod-4-6#faster-zurl-rejection) — `URL.canParse()` вместо конструктора, выбрасывающего исключение (примерно в 50 раз быстрее на невалидном вводе, в 4.6.4)
- [Удержание памяти в рекурсивных схемах](https://zod.dev/blog/zod-4-6#memory-retention-in-recursive-schemas) — освобождает разобранный ввод, исправляя регрессию нехватки памяти из 4.5
- [`@zod/mini`](https://zod.dev/packages/mini) — Zod Mini как отдельный пакет, версии которого синхронизированы с `zod` начиная с 4.5

## `.validate()`

Автономная булева валидация в Zod, Zod Mini и Zod Core. Она отвечает на вопрос «валиден ли этот ввод?», не создавая `ZodError`, поэтому отказ обходится дёшево. Возвращаемый тип — это защита типа (type guard) на входном типе схемы.

```ts
z.validate(z.string(), "hi"); // true
z.validate(z.string(), 42);   // false
```

Это также метод на схемах Zod Classic. ([#6547](https://github.com/colinhacks/zod/pull/6547))

```ts
const Player = z.object({
  username: z.string(),
  xp: z.number(),
});

if (Player.validate(data)) {
  data.username; // narrowed
}
```

В сочетании с [`z.compile()`](https://zod.dev/compile) это может быть до 35 раз быстрее, чем `.safeParse().success`, на невалидном вводе.

![Время на вызов при невалидном вводе, схемы скомпилированы через z.compile(); safeParse().success показан серой полосой, а .validate() — синей полосой внутри неё: объединение из 3 объектов — 28 нс (в 34,9 раза быстрее), массив из 10 строк — 23 нс (в 24,6 раза), кортеж из 3 элементов — 28 нс (в 16,1 раза), объект с 5 ключами — 21 нс (в 16,3 раза), размеченное объединение из 3 — 21 нс (в 15,7 раза), z.number() — 19 нс (в 13,8 раза), z.string() — 19 нс (в 13,2 раза), z.boolean() — 19 нс (в 13,7 раза); до 34,9 раза быстрее](https://zod.dev/blog/validate-compiled-invalid-light.svg)

*Время на вызов при невалидном вводе, компиляция через z.compile() — меньше значит лучше ([бенчмарк](https://github.com/colinhacks/zod/blob/main/packages/bench/validate-vs-safeparse.ts)).*

#### Без компиляции

Без компиляции это до 5,9 раза быстрее. Экономия — в объекте результата: `.safeParse()` выделяет его с парой аксессоров при каждом вызове, а `.validate()` не выделяет ничего.

![Время на вызов при невалидном вводе, обычные схемы; safeParse().success показан серой полосой, а .validate() — синей полосой внутри неё: объединение из 3 объектов — 659 нс (в 1,5 раза быстрее), массив из 10 строк — 211 нс (в 2,3 раза), кортеж из 3 элементов — 166 нс (в 2,5 раза), размеченное объединение из 3 — 93 нс (в 3,3 раза), объект с 5 ключами — 75 нс (в 3,9 раза), z.number() — 47 нс (в 5,3 раза), z.string() — 42 нс (в 5,8 раза), z.boolean() — 42 нс (в 5,9 раза); до 5,9 раза быстрее](https://zod.dev/blog/validate-invalid-light.svg)

*Время на вызов при невалидном вводе, обычные схемы — меньше значит лучше ([бенчмарк](https://github.com/colinhacks/zod/blob/main/packages/bench/validate-vs-safeparse.ts)).*

Оба графика измеряют путь отказа. Ключевая особенность `.validate()` в том, что он может *завершиться досрочно* на первой обнаруженной проблеме вместо накопления полного массива `ZodIssue[]`.

> **Примечание.** Асинхронные уточнения покрываются методом `.validateAsync()`.

## `z.properties()`

Новый метод `.properties()` у `z.instanceof()` валидирует отдельные свойства экземпляра. В отличие от `z.object()` он валидирует *на месте*, поэтому хорошо работает с экземплярами классов. ([#6536](https://github.com/colinhacks/zod/pull/6536))

**Zod**

```ts
const okResponse = z.instanceof(Response).properties({
  ok: z.literal(true),
  status: z.number().min(200).max(299),
});
```

**Zod Mini**

```ts
const okResponse = z.instanceof(Response).check(...z.properties({
  ok: z.literal(true),
  status: z.number().check(z.minimum(200), z.maximum(299)),
}));
```

Входные данные возвращаются нетронутыми, поэтому прототип сохраняется и методы продолжают работать. Именно этого не может сделать `z.object()`: он вернул бы обычный объект, и `Response` исчез бы.

```ts
const res = await fetch("/api/user");

okResponse.parse(res) === res; // ✅ true
```

## `fromJSONSchema()`

В `z.fromJSONSchema()` теперь поддерживаются шесть дополнительных ключевых слов JSON Schema. ([#6535](https://github.com/colinhacks/zod/pull/6535))

- [`minProperties`](https://json-schema.org/understanding-json-schema/reference/object#size) / [`maxProperties`](https://json-schema.org/understanding-json-schema/reference/object#size)
- [`uniqueItems`](https://json-schema.org/understanding-json-schema/reference/array#uniqueItems)
- [`contains`](https://json-schema.org/understanding-json-schema/reference/array#contains)
- [`minContains`](https://json-schema.org/understanding-json-schema/reference/array#mincontains-maxcontains) / [`maxContains`](https://json-schema.org/understanding-json-schema/reference/array#mincontains-maxcontains)

```ts
const schema = z.fromJSONSchema({
  type: "object",
  minProperties: 2,      // also maxProperties
});

schema.parse({ a: 1 });        // ❌ too few properties
schema.parse({ a: 1, b: 2 });  // ✅
```

Обе границы количества свойств считают собственные ключи входного объекта. Уникальность массива структурная, поэтому `[{ a: 1 }, { a: 1 }]` — это дубликат.

```ts
z.fromJSONSchema({ type: "array", uniqueItems: true }).parse([{ a: 1 }, { a: 1 }]); // ❌

z.fromJSONSchema({
  type: "array",
  contains: { type: "number" },   // also minContains and maxContains
  minContains: 2,
}).parse(["a", 2]);               // ❌ only one number
```

## `z.iban()`

Новый строковый формат: IBAN в электронном формате с корректной контрольной суммой по ISO 7064 MOD 97-10. ([#6571](https://github.com/colinhacks/zod/pull/6571))

```ts
z.iban().parse("DE89370400440532013000"); // ✅
z.iban().parse("DE89370400440532013001"); // ❌ bad checksum
```

## `z.withParser()`

`z.compile()` строит свой парсер с помощью `new Function`, а строгая Content Security Policy это блокирует. `z.withParser()` — это тот же установщик сам по себе: он принимает парсер, сгенерированный в другом месте — на этапе сборки или нативным компилятором — и устанавливает его по тому же контракту. ([#6575](https://github.com/colinhacks/zod/pull/6575))

```ts
const Player = z.object({ username: z.string(), xp: z.number() });

// isPlayer is a type guard your build step generated
const Fast = z.withParser(Player, (input) =>
  isPlayer(input) ? { username: input.username, xp: input.xp } : z.INVALID
);
```

Переданный парсер владеет всем результатом целиком, поэтому он должен возвращать то же, что вернула бы схема. Этот пример заново собирает объект, а не возвращает свой ввод, потому что `z.object()` отбрасывает неизвестные ключи. Возврат `z.INVALID` передаёт ввод среде выполнения, которая остаётся единственным источником `ZodError`.

## Таджикская локаль

Таджикский (`tg`) присоединился к локалям в 4.6.1. ([#6581](https://github.com/colinhacks/zod/pull/6581), автор [@ismoil77](https://github.com/ismoil77))

```ts
z.config(z.locales.tg());
```

## Более быстрый CommonJS

TypeScript компилирует реэкспорт в геттер, и 252 из 255 экспортов в точке входа CommonJS в Zod 4.5 были геттерами. V8 не могла увидеть за геттером константную вызываемую функцию и поэтому не могла встроить вызов. Сборка 4.6 выдаёт обычные свойства и замораживает объект экспортов. На скомпилированной схеме `z.validate()` под `require` примерно в 3 раза быстрее, чем в Zod 4.5. ([#6564](https://github.com/colinhacks/zod/pull/6564))

```ts
const { z } = require("zod");
const CompiledPlayer = z.compile(Player);

z.validate(CompiledPlayer, data); // ~3x faster than Zod 4.5
```

Затронуты были только вызовы через пространство имён. Вызов метода вроде `Player.safeParse(data)` никогда не читает объект экспортов, а сборка ESM не изменилась.

## Более быстрое отклонение в `z.url()`

Начиная с 4.6.4 «голый» `z.url()` валидирует с помощью `URL.canParse()` вместо конструктора, выбрасывающего исключение, поэтому отклонение невалидного URL стоит около 90 нс вместо 4,6 мкс. С `hostname`, `protocol` или `normalize` он использует `URL.parse()`, который возвращает `null` вместо исключения; валидный нормализованный URL примерно на 5 % медленнее. ([#6588](https://github.com/colinhacks/zod/pull/6588))

```ts
z.validate(z.url(), "invalid"); // 4.6 µs in 4.6.3, 86 ns in 4.6.4
```

## Удержание памяти в рекурсивных схемах

Рекурсивная схема удерживала ввод и вывод своего последнего разбора до тех пор, пока следующий разбор их не заменит, поэтому одна долгоживущая схема закрепляла в памяти каждый объект, которого касалась. Zod 4.4 освобождал этот ввод, а Zod 4.5 — нет, что проявилось как сбой из-за нехватки памяти при прогоне линтера по всему репозиторию. Теперь состояние разбора на протяжении всего времени слабое: один разбор дерева из 29 тыс. узлов удерживает 2,2 МБ там, где раньше удерживалось 10,1 МБ, а рекурсивные разборы теряют на этом около 6 %. ([#6572](https://github.com/colinhacks/zod/pull/6572))

```ts
const Category = z.object({
  name: z.string(),
  get children() {
    return z.array(Category);
  },
});
```

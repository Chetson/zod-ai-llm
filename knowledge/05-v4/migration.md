---
title: "Руководство по миграции на Zod 4"
description: "Полный список изменений и инструкция по переходу с Zod 3 на Zod 4."
source: "https://zod.dev/v4/changelog"
category: "v4"
tags:
  - zod
  - v4
  - migration
  - breaking-changes
---

Это руководство по миграции перечисляет критические изменения (breaking changes) в Zod 4 в порядке от наиболее существенных к наименее существенным. Чтобы узнать больше о приросте производительности и новых возможностях Zod 4, прочитайте [вступительную статью](https://zod.dev/v4).

```
npm install zod@^4.0.0
```

Многие поведения и API Zod стали более интуитивными и согласованными. Описанные в этом документе критические изменения часто означают серьёзное улучшение качества жизни пользователей Zod. Настоятельно рекомендую прочитать это руководство полностью.

> **Примечание.** Zod 3 экспортировал ряд недокументированных квази-внутренних служебных типов и функций, которые не считаются частью публичного API. Их изменения здесь не описаны.

> **Примечание.** Доступен поддерживаемый сообществом кодмод (codemod) [`zod-v3-to-v4`](https://github.com/nicoespeon/zod-v3-to-v4).

## Настройка ошибок

Zod 4 унифицирует API настройки ошибок под единым параметром `error`. Раньше API настройки ошибок в Zod были фрагментированы и непоследовательны. В Zod 4 это приведено в порядок.

### параметр `message` объявлен устаревшим

Заменяет параметр `message` на `error`. Старый параметр `message` по-прежнему поддерживается, но объявлен устаревшим.

**Zod 4**

```ts
z.string().min(5, { error: "Too short." });
```

**Zod 3**

```ts
z.string().min(5, { message: "Too short." });
```

### удалены `invalid_type_error` и `required_error`

Параметры `invalid_type_error` / `required_error` удалены. Они были наспех добавлены много лет назад как способ настройки ошибок, менее многословный, чем `errorMap`. С ними было связано множество подводных камней (их нельзя использовать вместе с `errorMap`), и они не соответствуют реальным кодам проблем (issue) в Zod (кода проблемы `required` не существует).

Теперь их можно аккуратно выразить с помощью нового параметра `error`.

**Zod 4**

```ts
z.string({ 
  error: (issue) => issue.input === undefined 
    ? "This field is required" 
    : "Not a string" 
});
```

**Zod 3**

```ts
z.string({ 
  required_error: "This field is required",
  invalid_type_error: "Not a string", 
});
```

### удалён `errorMap`

Он переименован в `error`.

Карты ошибок (error maps) теперь также могут возвращать простую `string` (вместо `{message: string}`). Они также могут возвращать `undefined`, что говорит Zod передать управление следующей карте ошибок в цепочке.

**Zod 4**

```ts
z.string().min(5, {
  error: (issue) => {
    if (issue.code === "too_small") {
      return `Value must be >${issue.minimum}`
    }
  },
});
```

**Zod 3**

```ts
z.string({
  errorMap: (issue, ctx) => {
    if (issue.code === "too_small") {
      return { message: `Value must be >${issue.minimum}` };
    }
    return { message: ctx.defaultError };
  },
});
```

## `ZodError`

### обновлены форматы проблем (issues)

Форматы проблем значительно упрощены.

```ts
import * as z from "zod"; // v4

type IssueFormats = 
  | z.core.$ZodIssueInvalidType
  | z.core.$ZodIssueTooBig
  | z.core.$ZodIssueTooSmall
  | z.core.$ZodIssueInvalidStringFormat
  | z.core.$ZodIssueNotMultipleOf
  | z.core.$ZodIssueUnrecognizedKeys
  | z.core.$ZodIssueInvalidValue
  | z.core.$ZodIssueInvalidUnion
  | z.core.$ZodIssueInvalidKey // new: used for z.record/z.map 
  | z.core.$ZodIssueInvalidElement // new: used for z.map/z.set
  | z.core.$ZodIssueCustom;
```

Ниже приведён список типов проблем Zod 3 и их эквивалентов в Zod 4:

```ts
import * as z from "zod"; // v3

export type IssueFormats =
  | z.ZodInvalidTypeIssue // ♻️ renamed to z.core.$ZodIssueInvalidType
  | z.ZodTooBigIssue  // ♻️ renamed to z.core.$ZodIssueTooBig
  | z.ZodTooSmallIssue // ♻️ renamed to z.core.$ZodIssueTooSmall
  | z.ZodInvalidStringIssue // ♻️ z.core.$ZodIssueInvalidStringFormat
  | z.ZodNotMultipleOfIssue // ♻️ renamed to z.core.$ZodIssueNotMultipleOf
  | z.ZodUnrecognizedKeysIssue // ♻️ renamed to z.core.$ZodIssueUnrecognizedKeys
  | z.ZodInvalidUnionIssue // ♻️ renamed to z.core.$ZodIssueInvalidUnion
  | z.ZodCustomIssue // ♻️ renamed to z.core.$ZodIssueCustom
  | z.ZodInvalidEnumValueIssue // ❌ merged in z.core.$ZodIssueInvalidValue
  | z.ZodInvalidLiteralIssue // ❌ merged into z.core.$ZodIssueInvalidValue
  | z.ZodInvalidUnionDiscriminatorIssue // ❌ throws an Error at schema creation time
  | z.ZodInvalidArgumentsIssue // ❌ z.function throws ZodError directly
  | z.ZodInvalidReturnTypeIssue // ❌ z.function throws ZodError directly
  | z.ZodInvalidDateIssue // ❌ merged into invalid_type
  | z.ZodInvalidIntersectionTypesIssue // ❌ removed (throws regular Error)
  | z.ZodNotFiniteIssue // ❌ infinite values no longer accepted (invalid_type)
```

Хотя некоторые типы проблем Zod 4 были объединены, удалены и изменены, каждая проблема остаётся структурно похожей на свой аналог в Zod 3 (в большинстве случаев — идентичной). Все проблемы по-прежнему соответствуют тому же базовому интерфейсу, что и в Zod 3, поэтому большая часть типичной логики обработки ошибок будет работать без изменений.

```ts
export interface $ZodIssueBase {
  readonly code?: string;
  readonly input?: unknown;
  readonly path: PropertyKey[];
  readonly message: string;
}
```

### изменён приоритет карт ошибок

Приоритет карт ошибок изменён в сторону большей согласованности. В частности, карта ошибок, переданная в `.parse()`, *больше не* имеет приоритета над картой ошибок уровня схемы.

```ts
const mySchema = z.string({ error: () => "Schema-level error" });

// in Zod 3
mySchema.parse(12, { error: () => "Contextual error" }); // => "Contextual error"

// in Zod 4
mySchema.parse(12, { error: () => "Contextual error" }); // => "Schema-level error"
```

### `.format()` объявлен устаревшим

Метод `.format()` в `ZodError` объявлен устаревшим. Вместо него используйте функцию верхнего уровня `z.treeifyError()`. Дополнительную информацию см. в [документации по форматированию ошибок](https://zod.dev/error-formatting).

### `.flatten()` объявлен устаревшим

Метод `.flatten()` в `ZodError` также объявлен устаревшим. Вместо него используйте функцию верхнего уровня `z.treeifyError()`. Дополнительную информацию см. в [документации по форматированию ошибок](https://zod.dev/error-formatting).

### удалён `.formErrors`

Этот API был идентичен `.flatten()`. Он существует по историческим причинам и не документирован.

### удалён `.errors`

Этот API был псевдонимом `.issues` в Zod v3, но был удалён. Используйте `.issues`.

### `.addIssue()` и `.addIssues()` объявлены устаревшими

Вместо них при необходимости добавляйте элементы напрямую в массив `err.issues`.

```ts
myError.issues.push({ 
  // new issue
});
```

## `z.number()`

### нет бесконечных значений

`POSITIVE_INFINITY` и `NEGATIVE_INFINITY` больше не считаются допустимыми значениями для `z.number()`.

### `.safe()` больше не принимает числа с плавающей точкой

В Zod 3 `z.number().safe()` объявлен устаревшим. Теперь он ведёт себя идентично `.int()` (см. ниже). Важно, что это означает: он больше не принимает числа с плавающей точкой.

### `.int()` принимает только безопасные целые числа

API `z.number().int()` больше не принимает небезопасные целые числа (вне диапазона от `Number.MIN_SAFE_INTEGER` до `Number.MAX_SAFE_INTEGER`). Использование целых чисел вне этого диапазона вызывает самопроизвольные ошибки округления. (Кроме того: вам следует перейти на `z.int()`.)

## Обновления `z.string()`

### `.email()` и другие объявлены устаревшими

Строковые форматы теперь представлены как *подклассы* `ZodString`, а не как простые внутренние уточнения (refinements). Поэтому эти API перенесены в пространство имён `z` верхнего уровня. API верхнего уровня также менее многословны и лучше поддаются tree-shaking.

```ts
z.email();
z.uuid();
z.url();
z.emoji();         // validates a single emoji character
z.base64();
z.base64url();
z.nanoid();
z.cuid();
z.cuid2();
z.ulid();
z.ipv4();
z.ipv6();
z.cidrv4();          // ip range
z.cidrv6();          // ip range
z.iso.date();
z.iso.time();
z.iso.datetime();
z.iso.duration();
```

Формы методов (`z.string().email()`) по-прежнему существуют и работают как раньше, но теперь объявлены устаревшими.

```ts
z.string().email(); // ❌ deprecated
z.email(); // ✅ 
```

### более строгий `.uuid()`

Теперь `z.uuid()` проверяет UUID более строго в соответствии со спецификацией RFC 9562/4122; в частности, биты варианта (variant bits) должны быть `10` согласно спецификации. Для более мягкого валидатора «UUID-подобных» строк используйте `z.guid()`.

```ts
z.uuid(); // RFC 9562/4122 compliant UUID
z.guid(); // any 8-4-4-4-12 hex pattern
```

### нет паддинга в `.base64url()`

Паддинг больше не допускается в `z.base64url()` (ранее `z.string().base64url()`). Обычно строки base64url желательно делать без паддинга и безопасными для URL.

### удалён `z.string().ip()`

Он заменён отдельными методами `.ipv4()` и `.ipv6()`. Используйте `z.union()`, чтобы объединить их, если нужно принимать оба варианта.

```ts
z.string().ip() // ❌
z.ipv4() // ✅
z.ipv6() // ✅
```

### обновлён `z.string().ipv6()`

Теперь проверка выполняется с помощью конструктора `new URL()`, который гораздо надёжнее старого подхода на регулярных выражениях. Некоторые недопустимые значения, которые раньше проходили проверку, теперь могут её не пройти.

### удалён `z.string().cidr()`

Аналогично, он заменён отдельными методами `.cidrv4()` и `.cidrv6()`. Используйте `z.union()`, чтобы объединить их, если нужно принимать оба варианта.

```ts
z.string().cidr() // ❌
z.cidrv4() // ✅
z.cidrv6() // ✅
```

## Обновления `z.coerce`

Входной тип (input type) всех схем `z.coerce` теперь `unknown`.

```ts
const schema = z.coerce.string();
type schemaInput = z.input<typeof schema>;

// Zod 3: string;
// Zod 4: unknown;
```

Отсутствующий ключ в объектной схеме с полем `z.coerce.*` теперь приводит к ошибке. Используйте `.default()`, чтобы явно объявить запасное значение.

```ts
const schema = z.object({ foo: z.coerce.boolean() });
schema.parse({});

// Zod 3: { foo: false }
// Zod 4: ZodError: Invalid input: expected nonoptional, received undefined
```

## Обновления `.default()`

Применение `.default()` изменилось незначительно. Если на вход поступает `undefined`, `ZodDefault` прерывает процесс разбора и возвращает значение по умолчанию. Значение по умолчанию должно быть совместимо с *выходным типом* (output type).

```ts
const schema = z.string()
  .transform(val => val.length)
  .default(0); // should be a number
schema.parse(undefined); // => 0
```

В Zod 3 `.default()` ожидал значение, соответствующее *входному типу* (input type). `ZodDefault` разбирал значение по умолчанию вместо того, чтобы прерывать процесс. Поэтому значение по умолчанию должно быть совместимо с *входным типом* схемы.

```ts
// Zod 3
const schema = z.string()
  .transform(val => val.length)
  .default("tuna");
schema.parse(undefined); // => 4
```

Чтобы воспроизвести старое поведение, Zod реализует новый API `.prefault()`. Это сокращение от «pre-parse default» (значение по умолчанию до разбора).

```ts
// Zod 3
const schema = z.string()
  .transform(val => val.length)
  .prefault("tuna");
schema.parse(undefined); // => 4
```

## `z.object()`

### значения по умолчанию применяются внутри необязательных полей

Значения по умолчанию внутри ваших свойств применяются даже в необязательных полях. Это лучше соответствует ожиданиям и решает давнюю проблему удобства использования в Zod 3. Это незначительное изменение, которое может привести к поломкам в ветках кода, полагающихся на существование ключа, и т. п.

```ts
const schema = z.object({
  a: z.string().default("tuna").optional(),
});

schema.parse({});
// Zod 4: { a: "tuna" }
// Zod 3: {}
```

### `.strict()` и `.passthrough()` объявлены устаревшими

Эти методы, как правило, больше не нужны. Вместо них используйте функции верхнего уровня `z.strictObject()` и `z.looseObject()`.

```ts
// Zod 3
z.object({ name: z.string() }).strict();
z.object({ name: z.string() }).passthrough();

// Zod 4
z.strictObject({ name: z.string() });
z.looseObject({ name: z.string() });
```

> Эти методы по-прежнему доступны для обратной совместимости, и они не будут удалены. Они считаются устаревшими (legacy).

### `.strip()` объявлен устаревшим

Он никогда не был особенно полезен, поскольку был поведением по умолчанию для `z.object()`. Чтобы превратить строгий объект в «обычный», используйте `z.object(A.shape)`.

### удалён `.nonstrict()`

Этот давно устаревший псевдоним для `.strip()` удалён.

### удалён `.deepPartial()`

Он давно устарел в Zod 3 и теперь удалён в Zod 4. Прямой альтернативы этому API нет. В его реализации было множество подводных камней, а его использование, как правило, является антипаттерном.

### изменена необязательность `z.unknown()`

Типы `z.unknown()` и `z.any()` больше не помечаются как «необязательные для ключа» (key optional) в выводимых типах.

```ts
const mySchema = z.object({
  a: z.any(),
  b: z.unknown()
});
// Zod 3: { a?: any; b?: unknown };
// Zod 4: { a: any; b: unknown };
```

Начиная с `v4.4.0`, ключ требуется и во время разбора. Zod 4.0–4.3 принимал отсутствующий ключ, несмотря на выводимый тип выше; требование ключа — это исправление корректности (soundness fix).

```ts
mySchema.parse({}); // ❌ (✅ in v4.3 and earlier)
mySchema.parse({ a: undefined, b: undefined }); // ✅

// use .optional() for a key that may be absent
z.object({ a: z.any().optional() }).parse({}); // ✅
```

### `.merge()` объявлен устаревшим

Метод `.merge()` в `ZodObject` объявлен устаревшим в пользу `.extend()`. Метод `.extend()` предоставляет ту же функциональность, устраняет неоднозначность наследования строгости и обладает лучшей производительностью TypeScript.

```ts
// .merge (deprecated)
const ExtendedSchema = BaseSchema.merge(AdditionalSchema);

// .extend (recommended)
const ExtendedSchema = BaseSchema.extend(AdditionalSchema.shape);

// or use destructuring (best tsc performance)
const ExtendedSchema = z.object({
  ...BaseSchema.shape,
  ...AdditionalSchema.shape,
});
```

> **Примечание.** Для ещё лучшей производительности TypeScript рассмотрите использование деструктуризации объектов вместо `.extend()`. Подробности см. в [документации по API](https://zod.dev/api?id=extend).

## `z.nativeEnum()` объявлен устаревшим

Функция `z.nativeEnum()` теперь объявлена устаревшей в пользу просто `z.enum()`. API `z.enum()` перегружен так, чтобы поддерживать enum-подобный вход.

```ts
enum Color {
  Red = "red",
  Green = "green",
  Blue = "blue",
}

const ColorSchema = z.enum(Color); // ✅
```

В ходе этого рефакторинга `ZodEnum` ряд давно устаревших и избыточных возможностей был удалён. Все они были идентичны и существовали только по историческим причинам.

```ts
ColorSchema.enum.Red; // ✅ => "Red" (canonical API)
ColorSchema.Enum.Red; // ❌ removed
ColorSchema.Values.Red; // ❌ removed
```

## `z.array()`

### изменён тип `.nonempty()`

Теперь он ведёт себя идентично `z.array().min(1)`. Выводимый тип не меняется.

```ts
const NonEmpty = z.array(z.string()).nonempty();

type NonEmpty = z.infer<typeof NonEmpty>; 
// Zod 3: [string, ...string[]]
// Zod 4: string[]
```

Старое поведение теперь лучше выражается через `z.tuple()` с аргументом «rest». Это ближе к системе типов TypeScript.

```ts
z.tuple([z.string()], z.string());
// => [string, ...string[]]
```

## `z.promise()` объявлен устаревшим

Использовать `z.promise()` почти никогда не нужно. Если у вас есть вход, который может быть `Promise`, просто выполните `await` перед разбором его с помощью Zod.

> Если вы используете `z.promise` для определения асинхронной функции с помощью `z.function()`, это тоже больше не нужно; см. раздел [`ZodFunction`](#function) ниже.

## `z.function()`

Результат `z.function()` больше не является схемой Zod. Вместо этого он выступает как самостоятельная «фабрика функций» (function factory) для определения функций, валидируемых Zod. API также изменился: вы определяете схемы `input` и `output` заранее, вместо использования методов `args()` и `.returns()`.

**Zod 4**

```ts
const myFunction = z.function({
  input: [z.object({
    name: z.string(),
    age: z.number().int(),
  })],
  output: z.string(),
});

myFunction.implement((input) => {
  return `Hello ${input.name}, you are ${input.age} years old.`;
});
```

**Zod 3**

```ts
const myFunction = z.function()
  .args(z.object({
    name: z.string(),
    age: z.number().int(),
  }))
  .returns(z.string());

myFunction.implement((input) => {
  return `Hello ${input.name}, you are ${input.age} years old.`;
});
```

Если вам крайне необходима схема Zod с типом функции, рассмотрите [этот обходной путь](https://github.com/colinhacks/zod/issues/4143#issuecomment-2845134912).

### добавлен `.implementAsync()`

Чтобы определить асинхронную функцию, используйте `implementAsync()` вместо `implement()`.

```ts
myFunction.implementAsync(async (input) => {
  return `Hello ${input.name}, you are ${input.age} years old.`;
});
```

## `.refine()`

### игнорирует предикаты типов

В Zod 3 передача [предиката типа](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#using-type-predicates) в качестве функции уточнения всё ещё могла сужать тип схемы. Это не было документировано, но обсуждалось в некоторых issue. Теперь это не так.

```ts
const mySchema = z.unknown().refine((val): val is string => {
  return typeof val === "string"
});

type MySchema = z.infer<typeof mySchema>; 
// Zod 3: `string`
// Zod 4: still `unknown`
```

### удалён `ctx.path`

Новая архитектура разбора Zod не вычисляет массив `path` заранее. Это было необходимое изменение, которое открыло путь к радикальному повышению производительности Zod 4.

```ts
z.string().superRefine((val, ctx) => {
  ctx.path; // ❌ no longer available
});
```

### удалена функция в качестве второго аргумента

Следующая ужасающая перегрузка была удалена.

```ts
const longString = z.string().refine(
  (val) => val.length > 10,
  (val) => ({ message: `${val} is not more than 10 characters` })
);
```

## `z.ostring()` и другие удалены

Недокументированные удобные методы `z.ostring()`, `z.onumber()` и т. д. удалены. Это были сокращённые методы для определения необязательных строковых схем.

## `z.literal()`

### удалена поддержка `symbol`

Символы (symbols) не считаются литеральными значениями, их также нельзя просто сравнить с помощью `===`. Это было упущение в Zod 3.

## статические фабрики `.create()` удалены

Раньше все классы Zod определяли статический метод `.create()`. Теперь они реализованы как самостоятельные фабричные функции.

```ts
z.ZodString.create(); // ❌ 
```

## `z.record()`

### удалено использование с одним аргументом

Раньше `z.record()` можно было использовать с одним аргументом. Теперь это не поддерживается.

```ts
// Zod 3
z.record(z.string()); // ✅

// Zod 4
z.record(z.string()); // ❌
z.record(z.string(), z.string()); // ✅
```

### улучшена поддержка enum

Записи (records) стали намного умнее. В Zod 3 передача enum в `z.record()` в качестве схемы ключа приводила к частичному типу

```ts
const myRecord = z.record(z.enum(["a", "b", "c"]), z.number()); 
// { a?: number; b?: number; c?: number; }
```

В Zod 4 это уже не так. Выводимый тип — тот, который вы ожидаете, а Zod обеспечивает полноту (exhaustiveness); то есть он проверяет, что все ключи enum присутствуют во входе во время разбора.

```ts
const myRecord = z.record(z.enum(["a", "b", "c"]), z.number());
// { a: number; b: number; c: number; }
```

Чтобы воспроизвести старое поведение с необязательными ключами, используйте `z.partialRecord()`:

```ts
const myRecord = z.partialRecord(z.enum(["a", "b", "c"]), z.number());
// { a?: number; b?: number; c?: number; }
```

## `z.intersection()`

### выбрасывает `Error` при конфликте слияния

Пересечение (intersection) Zod разбирает вход по двум схемам, затем пытается объединить результаты. В Zod 3, когда результаты нельзя было объединить, Zod выбрасывал `ZodError` со специальной проблемой `"invalid_intersection_types"`.

В Zod 4 вместо этого будет выброшена обычная `Error`. Наличие необъединяемых результатов указывает на структурную проблему со схемой: пересечение двух несовместимых типов. Поэтому обычная ошибка здесь уместнее, чем ошибка валидации.

## Внутренние изменения

> Обычный пользователь Zod, скорее всего, может игнорировать всё, что ниже этой строки. Эти изменения не влияют на пользовательские API `z`.

Внутренних изменений слишком много, чтобы перечислять их здесь, но некоторые могут быть важны для обычных пользователей, которые (намеренно или нет) полагаются на определённые детали реализации. Эти изменения будут особенно интересны авторам библиотек, создающим инструменты поверх Zod.

### обновлены дженерики

Обобщённая (generic) структура нескольких классов изменилась. Пожалуй, самое значительное — изменение базового класса `ZodType`:

```ts
// Zod 3
class ZodType<Output, Def extends z.ZodTypeDef, Input = Output> {
  // ...
}

// Zod 4
class ZodType<Output = unknown, Input = unknown> {
  // ...
}
```

Второй дженерик `Def` полностью удалён. Вместо этого базовый класс теперь отслеживает только `Output` и `Input`. Если раньше значение `Input` по умолчанию совпадало с `Output`, то теперь оно по умолчанию равно `unknown`. Это позволяет обобщённым функциям, работающим с `z.ZodType`, во многих случаях вести себя более интуитивно.

```ts
function inferSchema<T extends z.ZodType>(schema: T): T {
  return schema;
};

inferSchema(z.string()); // z.ZodString
```

Необходимость в `z.ZodTypeAny` отпала; просто используйте `z.ZodType`.

### добавлен `z.core`

Многие служебные функции и типы перенесены в новый подпакет `zod/v4/core`, чтобы упростить переиспользование кода между Zod и Zod Mini.

```ts
import * as z from "zod/v4/core";

function handleError(iss: z.$ZodError) {
  // do stuff
}
```

Для удобства содержимое `zod/v4/core` также реэкспортируется из `zod` и `zod/mini` под пространством имён `z.core`.

```ts
import * as z from "zod";

function handleError(iss: z.core.$ZodError) {
  // do stuff
}
```

Дополнительную информацию о содержимом базовой подбиблиотеки см. в документации [Zod Core](https://zod.dev/packages/core).

### перемещён `._def`

Свойство `._def` теперь перемещено в `._zod.def`. Структура всех внутренних определений (defs) может измениться; это касается авторов библиотек, но здесь подробно не документируется.

### удалён `ZodEffects`

Это не влияет на пользовательские API, но это внутреннее изменение, которое стоит подчеркнуть. Это часть более масштабной перестройки того, как Zod обрабатывает *уточнения* (refinements).

Раньше и уточнения, и преобразования жили внутри класса-обёртки `ZodEffects`. Это означало, что добавление любого из них к схеме оборачивало исходную схему в экземпляр `ZodEffects`. В Zod 4 уточнения теперь живут внутри самих схем. Точнее, каждая схема содержит массив «проверок» (checks); концепция «проверки» нова в Zod 4 и обобщает понятие уточнения, включая потенциально обладающие побочными эффектами преобразования вроде `z.toLowerCase()`.

Это особенно заметно в API Zod Mini, который активно опирается на метод `.check()` для компоновки различных валидаций вместе.

```ts
import * as z from "zod/mini";

z.string().check(
  z.minLength(10),
  z.maxLength(100),
  z.toLowerCase(),
  z.trim(),
);
```

### добавлен `ZodTransform`

Тем временем преобразования (transforms) перенесены в выделенный класс `ZodTransform`. Этот класс схемы представляет преобразование входа; фактически теперь можно определять и автономные преобразования:

```ts
import * as z from "zod";

const schema = z.transform(input => String(input));

schema.parse(12); // => "12"
```

В основном это используется вместе с `ZodPipe`. Метод `.transform()` теперь возвращает экземпляр `ZodPipe`.

```ts
z.string().transform(val => val); // ZodPipe<ZodString, ZodTransform>
```

### удалён `ZodPreprocess`

Как и в случае с `.transform()`, функция `z.preprocess()` теперь возвращает экземпляр `ZodPipe`, а не выделенный экземпляр `ZodPreprocess`.

```ts
z.preprocess(val => val, z.string()); // ZodPipe<ZodTransform, ZodString>
```

### удалён `ZodBranded`

Брендирование (branding) теперь реализуется прямым изменением выводимого типа, а не выделенным классом `ZodBranded`. Пользовательские API остаются прежними.

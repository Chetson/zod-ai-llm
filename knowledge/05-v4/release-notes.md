---
title: "Что нового в Zod 4"
description: "Release notes Zod 4: производительность, Zod Mini, метаданные, JSON Schema и другие изменения."
source: "https://zod.dev/v4"
category: "v4"
tags:
  - zod
  - v4
  - release-notes
  - performance
---

После года активной разработки Zod 4 стабилен! Он быстрее, компактнее, эффективнее для `tsc` и реализует некоторые давно запрошенные возможности.

> **Примечание.** Огромная благодарность [Clerk](https://go.clerk.com/zod-clerk), которые поддержали мою работу над Zod 4 через свою чрезвычайно щедрую [OSS Fellowship](https://clerk.com/blog/zod-fellowship). Они были потрясающим партнёром на протяжении всего процесса разработки (занявшего гораздо больше времени, чем предполагалось!).

## Версионирование

Чтобы обновиться:

```
npm install zod@^4.0.0
```

Полный список ломающих изменений смотрите в [руководстве по миграции](https://zod.dev/v4/changelog). Эта публикация посвящена новым возможностям и улучшениям.

## Зачем нужна новая мажорная версия?

Zod v3.0 вышел в мае 2021 года (!). Тогда у Zod было 2700 звёзд на GitHub и 600 тыс. загрузок в неделю. Сегодня у него 37.8 тыс. звёзд и 31 млн загрузок в неделю (рост с 23 млн, когда бета-версия вышла 6 недель назад!). После 24 минорных версий кодовая база Zod 3 достигла потолка; наиболее часто запрашиваемые возможности и улучшения требуют ломающих изменений.

Zod 4 одним махом исправляет целый ряд давних ограничений дизайна Zod 3, открывая путь для нескольких давно запрошенных возможностей и огромного скачка производительности. Он закрывает 9 из [10 самых популярных открытых issue](https://github.com/colinhacks/zod/issues?q=is%3Aissue%20state%3Aopen%20sort%3Areactions-%2B1-desc) Zod. Хочется верить, что он станет новой основой на много лет вперёд.

Для быстро просматриваемого обзора нового смотрите оглавление. Нажмите на любой пункт, чтобы перейти к соответствующему разделу.

## Бенчмарки

Вы можете запустить эти бенчмарки самостоятельно в репозитории Zod:

```sh 
$ git clone git@github.com:colinhacks/zod.git
$ cd zod
$ git switch v4
$ nub install
```

Затем, чтобы запустить конкретный бенчмарк:

```sh
$ nub run bench <name>
```

### Парсинг строк в 14 раз быстрее

```sh
$ nub run bench string
runtime: node v22.13.0 (arm64-darwin)

benchmark      time (avg)             (min … max)       p75       p99      p999
------------------------------------------------- -----------------------------
• z.string().parse
------------------------------------------------- -----------------------------
zod3          363 µs/iter       (338 µs … 683 µs)    351 µs    467 µs    572 µs
zod4       24'674 ns/iter    (21'083 ns … 235 µs) 24'209 ns 76'125 ns    120 µs

summary for z.string().parse
  zod4
   14.71x faster than zod3
```

### Парсинг массивов в 7 раз быстрее

```sh
$ nub run bench array
runtime: node v22.13.0 (arm64-darwin)

benchmark      time (avg)             (min … max)       p75       p99      p999
------------------------------------------------- -----------------------------
• z.array() parsing
------------------------------------------------- -----------------------------
zod3          147 µs/iter       (137 µs … 767 µs)    140 µs    246 µs    520 µs
zod4       19'817 ns/iter    (18'125 ns … 436 µs) 19'125 ns 44'500 ns    137 µs

summary for z.array() parsing
  zod4
   7.43x faster than zod3
```

### Парсинг объектов в 6.5 раза быстрее

Здесь запускается [бенчмарк библиотек валидации Moltar](https://moltar.github.io/typescript-runtime-type-benchmarks/).

```sh
$ nub run bench object-moltar
benchmark      time (avg)             (min … max)       p75       p99      p999
------------------------------------------------- -----------------------------
• z.object() safeParse
------------------------------------------------- -----------------------------
zod3          805 µs/iter     (771 µs … 2'802 µs)    804 µs    928 µs  2'802 µs
zod4          124 µs/iter     (118 µs … 1'236 µs)    119 µs    231 µs    329 µs

summary for z.object() safeParse
  zod4
   6.5x faster than zod3
```

## Сокращение числа инстанциаций `tsc` в 100 раз

Рассмотрим следующий простой файл:

```ts
import * as z from "zod";

export const A = z.object({
  a: z.string(),
  b: z.string(),
  c: z.string(),
  d: z.string(),
  e: z.string(),
});

export const B = A.extend({
  f: z.string(),
  g: z.string(),
  h: z.string(),
});
```

Компиляция этого файла с помощью `tsc --extendedDiagnostics` при использовании `"zod/v3"` даёт более 25000 инстанциаций типов. С `"zod/v4"` — лишь около 175.

> **Примечание.** В репозитории Zod есть площадка для бенчмарков `tsc`. Попробуйте сами с помощью компиляторных бенчмарков в `packages/tsc`. Точные числа могут меняться по мере развития реализации.
>
> ```sh
> $ cd packages/tsc
> $ nub run bench object-with-extend
> ```

Что ещё важнее, Zod 4 переработал и упростил дженерики `ZodObject` и других классов схем, чтобы избежать некоторых пагубных «взрывов инстанциаций». Например, многократное чередование `.extend()` и `.omit()` — то, что раньше вызывало проблемы у компилятора:

```ts
import * as z from "zod";

export const a = z.object({
  a: z.string(),
  b: z.string(),
  c: z.string(),
});

export const b = a.omit({
  a: true,
  b: true,
  c: true,
});

export const c = b.extend({
  a: z.string(),
  b: z.string(),
  c: z.string(),
});

export const d = c.omit({
  a: true,
  b: true,
  c: true,
});

export const e = d.extend({
  a: z.string(),
  b: z.string(),
  c: z.string(),
});

export const f = e.omit({
  a: true,
  b: true,
  c: true,
});

export const g = f.extend({
  a: z.string(),
  b: z.string(),
  c: z.string(),
});

export const h = g.omit({
  a: true,
  b: true,
  c: true,
});

export const i = h.extend({
  a: z.string(),
  b: z.string(),
  c: z.string(),
});

export const j = i.omit({
  a: true,
  b: true,
  c: true,
});

export const k = j.extend({
  a: z.string(),
  b: z.string(),
  c: z.string(),
});

export const l = k.omit({
  a: true,
  b: true,
  c: true,
});

export const m = l.extend({
  a: z.string(),
  b: z.string(),
  c: z.string(),
});

export const n = m.omit({
  a: true,
  b: true,
  c: true,
});

export const o = n.extend({
  a: z.string(),
  b: z.string(),
  c: z.string(),
});

export const p = o.omit({
  a: true,
  b: true,
  c: true,
});

export const q = p.extend({
  a: z.string(),
  b: z.string(),
  c: z.string(),
});
```

В Zod 3 это занимало `4000ms` на компиляцию; а дополнительные вызовы `.extend()` вызывали ошибку «Possibly infinite». В Zod 4 это компилируется за `400ms`, в `10x` раз быстрее.

> В сочетании с грядущим компилятором [`tsgo`](https://github.com/microsoft/typescript-go) производительность редактора с Zod 4 будет масштабироваться на гораздо большие схемы и кодовые базы.

## Сокращение базового бандла в 2 раза

Рассмотрим следующий простой скрипт.

```ts
import * as z from "zod";

const schema = z.boolean();

schema.parse(true);
```

Он максимально прост, насколько это возможно в вопросах валидации. Это намеренно; так удобно измерять *размер базового бандла (core bundle size)* — код, который попадёт в бандл даже в простых случаях. Мы соберём его с помощью `rollup`, используя и Zod 3, и Zod 4, и сравним итоговые бандлы.

| Пакет | Бандл (gzip) |
|---------|--------------|
| Zod 3   | `12.47kb`      |
| Zod 4   | `5.36kb`       |

Базовый бандл в Zod 4 примерно на 57% меньше (в 2.3 раза). Это хорошо! Но можно сделать намного лучше.

## Представляем Zod Mini

API Zod, построенный на методах, принципиально плохо поддаётся tree-shaking. Даже наш простой скрипт с `z.boolean()` подтягивает реализации кучи методов, которые мы не использовали, вроде `.optional()`, `.array()` и т. д. Более компактные реализации помогут лишь до определённого предела. Здесь на сцену выходит Zod Mini.

```sh
npm install zod@^4.0.0
```

Это вариант Zod с функциональным API, поддающимся tree-shaking, который взаимно однозначно соответствует `zod`. Там, где Zod использует методы, Zod Mini обычно использует функции-обёртки:

**Zod Mini**

```ts
import * as z from "zod/mini";

z.optional(z.string());

z.union([z.string(), z.number()]);

z.extend(z.object({ /* ... */ }), { age: z.number() });
```

**Zod**

```ts
import * as z from "zod";

z.string().optional();

z.string().or(z.number());

z.object({ /* ... */ }).extend({ age: z.number() });
```

Не все методы исчезли! Методы разбора идентичны в Zod и Zod Mini:

```ts
import * as z from "zod/mini";

z.string().parse("asdf");
z.string().safeParse("asdf");
await z.string().parseAsync("asdf");
await z.string().safeParseAsync("asdf");
```

Есть также универсальный метод `.check()`, используемый для добавления уточнений.

**Zod Mini**

```ts
import * as z from "zod/mini";

z.array(z.number()).check(
  z.minLength(5), 
  z.maxLength(10),
  z.refine(arr => arr.includes(5))
);
```

**Zod**

```ts
import * as z from "zod";

z.array(z.number())
  .min(5)
  .max(10)
  .refine(arr => arr.includes(5));
```

В Zod Mini доступны следующие уточнения верхнего уровня. Достаточно очевидно, каким методам Zod они соответствуют.

```ts
import * as z from "zod/mini";

// custom checks
z.refine();

// first-class checks
z.lt(value);
z.lte(value); // alias: z.maximum()
z.gt(value);
z.gte(value); // alias: z.minimum()
z.positive();
z.negative();
z.nonpositive();
z.nonnegative();
z.multipleOf(value);
z.maxSize(value);
z.minSize(value);
z.size(value);
z.maxLength(value);
z.minLength(value);
z.length(value);
z.regex(regex);
z.lowercase();
z.uppercase();
z.includes(value);
z.startsWith(value);
z.endsWith(value);
z.property(key, schema); // for object schemas; check `input[key]` against `schema`
z.mime(value); // for file schemas (see below)

// overwrites (these *do not* change the inferred type!)
z.overwrite(value => newValue);
z.normalize();
z.trim();
z.toLowerCase();
z.toUpperCase();
```

Этот более функциональный API упрощает для бандлеров tree-shaking неиспользуемых API. Хотя обычный Zod по-прежнему рекомендован для большинства случаев использования, проектам с необычно жёсткими ограничениями на размер бандла стоит рассмотреть Zod Mini.

### Сокращение базового бандла в 6.6 раза

Вот скрипт сверху, обновлённый для использования `"zod/mini"` вместо `"zod"`.

```ts
import * as z from "zod/mini";

const schema = z.boolean();
schema.parse(false);
```

Когда мы собираем его с помощью `rollup`, размер бандла в gzip составляет `1.88kb`. Это сокращение базового бандла на 85% (в 6.6 раза) по сравнению с `zod@3`.

| Пакет   | Бандл (gzip) |
|-----------|--------------|
| Zod 3     |  `12.47kb`      |
| Zod 4 (обычный)     | `5.36kb`       |
| Zod 4 (mini) | `1.88kb`       |

Узнать больше можно на специальной странице документации [`zod/mini`](https://zod.dev/packages/mini). Полные сведения об API встроены в существующие страницы документации; блоки кода содержат отдельные вкладки для `"Zod"` и `"Zod Mini"` везде, где их API различаются.

## Метаданные

Zod 4 представляет новую систему для добавления строго типизированных метаданных к вашим схемам. Метаданные хранятся не внутри самой схемы; вместо этого они хранятся в «реестре схем (schema registry)», который связывает схему с некоторыми типизированными метаданными. Чтобы создать реестр с помощью `z.registry()`:

```ts
import * as z from "zod";

const myRegistry = z.registry<{ title: string; description: string }>();
```

Чтобы добавить схемы в ваш реестр:

```ts
const emailSchema = z.string().email();

myRegistry.add(emailSchema, { title: "Email address", description: "..." });
myRegistry.get(emailSchema);
// => { title: "Email address", ... }
```

Как вариант, для удобства можно использовать метод `.register()` на схеме:

```ts
emailSchema.register(myRegistry, { title: "Email address", description: "..." })
// => returns emailSchema
```

### Глобальный реестр

Zod также экспортирует глобальный реестр `z.globalRegistry`, который принимает некоторые общие метаданные, совместимые с JSON Schema:

```ts
z.globalRegistry.add(z.string(), { 
  id: "email_address",
  title: "Email address",
  description: "Provide your email",
  examples: ["naomie@example.com"],
  extraKey: "Additional properties are also allowed"
});
```

### `.meta()`

Чтобы удобно добавить схему в `z.globalRegistry`, используйте метод `.meta()`.

```ts
z.string().meta({ 
  id: "email_address",
  title: "Email address",
  description: "Provide your email",
  examples: ["naomie@example.com"],
  // ...
});
```

> **Примечание.** Для совместимости с Zod 3 метод `.describe()` по-прежнему доступен, но предпочтителен `.meta()`.
>
> ```ts
> z.string().describe("An email address");
>
> // equivalent to
> z.string().meta({ description: "An email address" });
> ```

## Преобразование в JSON Schema

Zod 4 представляет встроенное (first-party) преобразование в JSON Schema через `z.toJSONSchema()`.

```ts
import * as z from "zod";

const mySchema = z.object({name: z.string(), points: z.number()});

z.toJSONSchema(mySchema);
// => {
//   type: "object",
//   properties: {
//     name: {type: "string"},
//     points: {type: "number"},
//   },
//   required: ["name", "points"],
// }
```

Любые метаданные в `z.globalRegistry` автоматически включаются в вывод JSON Schema.

```ts
const mySchema = z.object({
  firstName: z.string().describe("Your first name"),
  lastName: z.string().meta({ title: "last_name" }),
  age: z.number().meta({ examples: [12, 99] }),
});

z.toJSONSchema(mySchema);
// => {
//   type: 'object',
//   properties: {
//     firstName: { type: 'string', description: 'Your first name' },
//     lastName: { type: 'string', title: 'last_name' },
//     age: { type: 'number', examples: [ 12, 99 ] }
//   },
//   required: [ 'firstName', 'lastName', 'age' ]
// }

```

О том, как настраивать генерируемую JSON Schema, смотрите в [документации по JSON Schema](https://zod.dev/json-schema).

## Рекурсивные объекты

Это было неожиданно. После многих лет попыток решить эту проблему я наконец [нашёл способ](https://x.com/colinhacks/status/1919286275133378670) корректно выводить рекурсивные типы объектов в Zod. Чтобы определить рекурсивный тип:

```ts
const Category = z.object({
  name: z.string(),
  get subcategories(){
    return z.array(Category)
  }
});

type Category = z.infer<typeof Category>;
// { name: string; subcategories: Category[] }
```

Вы также можете представить *взаимно рекурсивные типы*:

```ts
const User = z.object({
  email: z.email(),
  get posts(){
    return z.array(Post)
  }
});

const Post = z.object({
  title: z.string(),
  get author(){
    return User
  }
});
```

В отличие от подхода Zod 3 к рекурсивным типам, здесь не требуется приведение типов. Полученные схемы — это обычные экземпляры `ZodObject` с полным набором доступных методов.

```ts
Post.pick({ title: true })
Post.partial();
Post.extend({ publishDate: z.date() });
```

## Схемы файлов

Чтобы валидировать экземпляры `File`:

```ts
const fileSchema = z.file();

fileSchema.min(10_000); // minimum .size (bytes)
fileSchema.max(1_000_000); // maximum .size (bytes)
fileSchema.mime(["image/png"]); // MIME type
```

## Интернационализация

Zod 4 представляет новый API `locales` для глобального перевода сообщений об ошибках на разные языки.

```ts
import * as z from "zod";
import { en } from "zod/locales";

// configure English locale (default)
z.config(en());
```

Полный список поддерживаемых локалей смотрите в разделе [Настройка ошибок](https://zod.dev/error-customization#locales); этот раздел всегда обновляется списком поддерживаемых языков по мере их появления.

## Красивое форматирование ошибок

Популярность пакета [`zod-validation-error`](https://www.npmjs.com/package/zod-validation-error) показывает, что есть значительный спрос на официальный API для красивого форматирования ошибок. Если вы сейчас используете этот пакет, непременно продолжайте его использовать.

Теперь Zod реализует функцию верхнего уровня `z.prettifyError` для преобразования `ZodError` в удобочитаемую форматированную строку.

```ts
const myError = new z.ZodError([
  {
    code: 'unrecognized_keys',
    keys: [ 'extraField' ],
    path: [],
    message: 'Unrecognized key: "extraField"'
  },
  {
    expected: 'string',
    code: 'invalid_type',
    path: [ 'username' ],
    message: 'Invalid input: expected string, received number'
  },
  {
    origin: 'number',
    code: 'too_small',
    minimum: 0,
    inclusive: true,
    path: [ 'favoriteNumbers', 1 ],
    message: 'Too small: expected number to be >=0'
  }
]);

z.prettifyError(myError);
```

Она возвращает следующую красиво отформатированную многострочную строку:

```ts
✖ Unrecognized key: "extraField"
✖ Invalid input: expected string, received number
  → at username
✖ Invalid input: expected number, received string
  → at favoriteNumbers[1]
```

Сейчас форматирование не настраивается; в будущем это может измениться.

## Форматы строк верхнего уровня

Все «форматы строк» (email и т. д.) повышены до функций верхнего уровня в модуле `z`. Это и лаконичнее, и лучше поддаётся tree-shaking. Эквивалентные методы (`z.string().email()` и т. д.) по-прежнему доступны, но устарели. Они будут удалены в следующей мажорной версии.

```ts
z.email();
z.uuidv4();
z.uuidv6();
z.uuidv7();
z.ipv4();
z.ipv6();
z.cidrv4();
z.cidrv6();
z.url();
z.e164();
z.base64();
z.base64url();
z.jwt();
z.lowercase();
z.iso.date();
z.iso.datetime();
z.iso.duration();
z.iso.time();
```

### Пользовательское регулярное выражение для email

API `z.email()` теперь поддерживает пользовательское регулярное выражение. Не существует одного канонического regex для email; разные приложения могут выбирать более или менее строгий вариант. Для удобства Zod экспортирует некоторые распространённые.

```ts
// Zod's default email regex (Gmail rules)
// see colinhacks.com/essays/reasonable-email-regex
z.email(); // z.regexes.email

// the regex used by browsers to validate input[type=email] fields
// https://developer.mozilla.org/en-US/docs/Web/HTML/Element/input/email
z.email({ pattern: z.regexes.html5Email });

// the classic emailregex.com regex (RFC 5322)
z.email({ pattern: z.regexes.rfc5322Email });

// a loose regex that allows Unicode (good for intl emails)
z.email({ pattern: z.regexes.unicodeEmail });
```

## Типы шаблонных литералов

Zod 4 реализует `z.templateLiteral()`. Типы шаблонных литералов (template literal types) — пожалуй, самая крупная возможность системы типов TypeScript, которая ранее не поддавалась представлению.

```ts
const hello = z.templateLiteral(["hello, ", z.string()]);
// `hello, ${string}`

const cssUnits = z.enum(["px", "em", "rem", "%"]);
const css = z.templateLiteral([z.number(), cssUnits]);
// `${number}px` | `${number}em` | `${number}rem` | `${number}%`

const email = z.templateLiteral([
  z.string().min(1),
  "@",
  z.string().max(64),
]);
// `${string}@${string}` (the min/max refinements are enforced!)
```

Каждый тип схемы Zod, который можно преобразовать в строку, хранит внутренний regex: строки, форматы строк вроде `z.email()`, числа, boolean, bigint, перечисления (enum), литералы, undefined/optional, null/nullable и другие шаблонные литералы. Конструктор `z.templateLiteral` объединяет их в супер-regex, поэтому такие вещи, как форматы строк (`z.email()`), корректно соблюдаются (но пользовательские уточнения — нет!).

Дополнительную информацию смотрите в [документации по шаблонным литералам](https://zod.dev/api#template-literals).

## Числовые форматы

Добавлены новые числовые «форматы» для представления целочисленных типов и типов с плавающей точкой фиксированной ширины. Они возвращают экземпляр `ZodNumber` с уже добавленными корректными включающими ограничениями минимума/максимума.

```ts
z.int();      // [Number.MIN_SAFE_INTEGER, Number.MAX_SAFE_INTEGER]
z.float32();  // [-3.4028234663852886e38, 3.4028234663852886e38]
z.float64();  // [-1.7976931348623157e308, 1.7976931348623157e308]
z.int32();    // [-2147483648, 2147483647]
z.uint32();   // [0, 4294967295]
```

Аналогично добавлены следующие числовые форматы для `bigint`. Эти целочисленные типы превышают то, что можно безопасно представить с помощью `number` в JavaScript, поэтому они возвращают экземпляр `ZodBigInt` с уже добавленными корректными включающими ограничениями минимума/максимума.

```ts
z.int64();    // [-9223372036854775808n, 9223372036854775807n]
z.uint64();   // [0n, 18446744073709551615n]
```

## Stringbool

Существующий API `z.coerce.boolean()` очень прост: ложные значения (`false`, `undefined`, `null`, `0`, `""`, `NaN` и т. д.) становятся `false`, истинные значения становятся `true`.

Это по-прежнему хороший API, и его поведение согласуется с другими API `z.coerce`. Но некоторые пользователи запросили более изощрённое «env-подобное» приведение к boolean. Для поддержки этого Zod 4 представляет `z.stringbool()`:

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

Чтобы настроить истинные и ложные значения:

```ts
z.stringbool({
  truthy: ["yes", "true"],
  falsy: ["no", "false"]
})
```

Дополнительную информацию смотрите в [документации `z.stringbool()`](https://zod.dev/api#stringbool).

## Упрощённая настройка ошибок

Большинство ломающих изменений в Zod 4 касается API *настройки ошибок*. В Zod 3 они были несколько запутанными; Zod 4 делает их значительно элегантнее, до такой степени, что, думаю, стоит выделить это здесь.

Коротко говоря, теперь есть единый параметр `error` для настройки ошибок, заменяющий следующие API:

Замените `message` на `error`. (Параметр `message` по-прежнему поддерживается, но устарел.)

```diff
- z.string().min(5, { message: "Too short." });
+ z.string().min(5, { error: "Too short." });
```

Замените `invalid_type_error` и `required_error` на `error` (синтаксис функции):

```diff
// Zod 3
- z.string({ 
-   required_error: "This field is required" 
-   invalid_type_error: "Not a string", 
- });

// Zod 4 
+ z.string({ error: (issue) => issue.input === undefined ? 
+  "This field is required" :
+  "Not a string" 
+ });
```

Замените `errorMap` на `error` (синтаксис функции):

```diff
// Zod 3 
- z.string({
-   errorMap: (issue, ctx) => {
-     if (issue.code === "too_small") {
-       return { message: `Value must be >${issue.minimum}` };
-     }
-     return { message: ctx.defaultError };
-   },
- });

// Zod 4
+ z.string({
+   error: (issue) => {
+     if (issue.code === "too_small") {
+       return `Value must be >${issue.minimum}`
+     }
+   },
+ });
```

## Обновлённый `z.discriminatedUnion()`

Дискриминированные объединения (discriminated unions) теперь поддерживают ряд типов схем, которые ранее не поддерживались, включая объединения и pipe-схемы:

```ts
const MyResult = z.discriminatedUnion("status", [
  // simple literal
  z.object({ status: z.literal("aaa"), data: z.string() }),
  // union discriminator
  z.object({ status: z.union([z.literal("bbb"), z.literal("ccc")]) }),
  // pipe discriminator
  z.object({ status: z.literal("fail").transform(val => val.toUpperCase()) }),
]);
```

Пожалуй, важнее всего то, что дискриминированные объединения теперь *композируются* — вы можете использовать одно дискриминированное объединение в качестве члена другого.

```ts
const BaseError = z.object({ status: z.literal("failed"), message: z.string() });

const MyResult = z.discriminatedUnion("status", [
  z.object({ status: z.literal("success"), data: z.string() }),
  z.discriminatedUnion("code", [
    BaseError.extend({ code: z.literal(400) }),
    BaseError.extend({ code: z.literal(401) }),
    BaseError.extend({ code: z.literal(500) })
  ])
]);
```

## Несколько значений в `z.literal()`

API `z.literal()` теперь дополнительно поддерживает несколько значений.

```ts
const httpCodes = z.literal([ 200, 201, 202, 204, 206, 207, 208, 226 ]);

// previously in Zod 3:
const httpCodes = z.union([
  z.literal(200),
  z.literal(201),
  z.literal(202),
  z.literal(204),
  z.literal(206),
  z.literal(207),
  z.literal(208),
  z.literal(226)
]);
```

## Уточнения хранятся внутри схем

В Zod 3 они хранились в классе `ZodEffects`, который оборачивал исходную схему. Это было неудобно, поскольку означало, что вы не можете чередовать `.refine()` с другими методами схемы вроде `.min()`.

```ts
z.string()
  .refine(val => val.includes("@"))
  .min(5);
// ^ ❌ Property 'min' does not exist on type ZodEffects<ZodString, string, string>
```

В Zod 4 уточнения (refinements) хранятся внутри самих схем, поэтому приведённый выше код работает как ожидается.

```ts
z.string()
  .refine(val => val.includes("@"))
  .min(5); // ✅
```

### `.overwrite()`

Метод `.transform()` чрезвычайно полезен, но у него есть один крупный недостаток: выходной тип больше не *интроспектируем* во время выполнения. Функция преобразования — чёрный ящик, который может вернуть что угодно. Это означает (среди прочего), что не существует надёжного способа преобразовать схему в JSON Schema.

```ts
const Squared = z.number().transform(val => val ** 2);
// => ZodPipe<ZodNumber, ZodTransform>
```

Zod 4 представляет новый метод `.overwrite()` для представления преобразований, которые *не меняют выведенный тип*. В отличие от `.transform()`, этот метод возвращает экземпляр исходного класса. Функция перезаписи (overwrite) хранится как уточнение, поэтому она не изменяет (и не может изменять) выведенный тип.

```ts
z.number().overwrite(val => val ** 2).max(100);
// => ZodNumber
```

> Существующие методы `.trim()`, `.toLowerCase()` и `.toUpperCase()` были переписаны с использованием `.overwrite()`.

## Расширяемая основа: `zod/v4/core`

Хотя это не будет актуально для большинства пользователей Zod, об этом стоит упомянуть. Добавление Zod Mini потребовало создания общего подпакета `zod/v4/core`, который содержит базовую функциональность, общую для Zod и Zod Mini.

Сначала я сопротивлялся этому, но теперь вижу в нём одну из важнейших возможностей Zod 4. Он позволяет Zod подняться с уровня простой библиотеки до быстрой «подложки» (substrate) для валидации, которую можно вкраплять в другие библиотеки.

Если вы создаёте библиотеку схем, обратитесь к реализациям Zod и Zod Mini, чтобы увидеть, как строить поверх основы, которую предоставляет `zod/v4/core`. Не стесняйтесь обращаться в GitHub discussions или через [X](https://x.com/colinhacks)/[Bluesky](https://bsky.app/profile/colinhacks.com) за помощью или отзывами.

## Заключение

Я планирую написать серию дополнительных публикаций, объясняющих процесс проектирования некоторых крупных возможностей, таких как Zod Mini. Я обновлю этот раздел, когда они будут опубликованы.

Для авторов библиотек теперь есть специальное руководство [Для авторов библиотек](https://zod.dev/library-authors), описывающее лучшие практики построения поверх Zod. Оно отвечает на распространённые вопросы о том, как одновременно поддерживать Zod 3 и Zod 4 (включая Mini).

```sh
pnpm upgrade zod@latest
```

Счастливого разбора!
— Colin McDonnell [@colinhacks](https://x.com/colinhacks)

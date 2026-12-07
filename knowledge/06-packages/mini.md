---
title: "Zod Mini"
description: "Древовидно-встряхиваемый (tree-shakable) вариант Zod для минимального размера бандла."
source: "https://zod.dev/packages/mini"
category: "packages"
tags:
  - zod
  - packages
  - zod-mini
  - tree-shaking
---

> **Информация.** **Примечание** — документация Zod Mini перемежается с обычной документацией Zod через блоки кода с вкладками. Эта страница объясняет, почему Zod Mini существует, когда его использовать и какие есть ключевые отличия от обычного Zod.

Zod Mini — древовидно-встряхиваемый (tree-shakable) вариант Zod. Чтобы попробовать его:

```sh
npm install zod@^4.0.0
```

Чтобы импортировать его:

```ts
import * as z from "zod/mini";
```

Тот же API опубликован как отдельный пакет `@zod/mini`, который реэкспортирует `zod/mini` из peer-зависимости на `zod`. Его версия следует за `zod`.

```sh
npm install zod @zod/mini
```

```ts
import * as z from "@zod/mini";
```

Zod Mini реализует ровно ту же функциональность, что и `zod`, но с использованием *функционального*, *древовидно-встряхиваемого* API. Если вы переходите с `zod`, это означает, что вы, как правило, будете использовать *функции* вместо методов.

```ts
// regular Zod
const mySchema = z.string().optional().nullable();

// Zod Mini
const mySchema = z.nullable(z.optional(z.string()));
```

## Древовидное встряхивание (tree-shaking)

Древовидное встряхивание (tree-shaking) — это техника, используемая современными сборщиками для удаления неиспользуемого кода из итогового бандла. Её также называют *устранением мёртвого кода* (dead-code elimination).

В обычном Zod схемы предоставляют набор удобных методов для выполнения некоторых распространённых операций (например, `.min()` у строковых схем). Сборщики, как правило, не могут удалять («встряхивать») неиспользуемые реализации методов из вашего бандла, но они могут удалять неиспользуемые функции верхнего уровня. Поэтому API Zod Mini использует больше функций, чем методов.

```ts
// regular Zod
z.string().min(5).max(10).trim()

// Zod Mini
z.string().check(z.minLength(5), z.maxLength(10), z.trim());
```

Чтобы дать общее представление о сокращении размера бандла, рассмотрите этот простой скрипт:

```ts
z.boolean().parse(true)
```

Сборка этого кода с Zod и Zod Mini даёт следующие размеры бандла. Zod Mini даёт сокращение на 64%.

| Пакет | Размер бандла (gzip) |
|---------|-------------|
| Zod Mini | `2.12kb` |
| Zod | `5.91kb` |

С чуть более сложной схемой, включающей объектные типы:

```ts
const schema = z.object({ a: z.string(), b: z.number(), c: z.boolean() });

schema.parse({
  a: "asdf",
  b: 123,
  c: true,
});
```

| Пакет | Размер бандла (gzip) |
|---------|-------------|
| Zod Mini | `4.0kb` |
| Zod | `13.1kb` |

Это даёт представление о порядке размеров бандла. Внимательно посмотрите на эти цифры и проведите собственные замеры, чтобы определить, оправдано ли использование Zod Mini в вашем случае.

## Когда (не) стоит использовать Zod Mini

В целом вам, вероятно, стоит использовать обычный Zod, если у вас нет необычно жёстких ограничений по размеру бандла. Многие разработчики сильно переоценивают важность размера бандла для производительности приложения. На практике размер бандла в масштабе Zod (обычно `5-10kb`) имеет значение только при оптимизации фронтенд-бандлов для аудитории с медленными мобильными соединениями в сельских или развивающихся регионах.

Разберём некоторые соображения:

### DX

API Zod Mini более многословен и менее удобен для обнаружения (discoverable). Методы в API Zod гораздо легче находить и автодополнять через Intellisense, чем функции верхнего уровня в Zod Mini. Быстро собрать схему с помощью цепочек API невозможно. (Говоря как создатель Zod: я потратил много времени на то, чтобы сделать API Zod Mini максимально эргономичным, но у меня всё равно сильное предпочтение стандартному API Zod.)

### Разработка на бэкенде

Если вы используете Zod на бэкенде, размер бандла в масштабе Zod не имеет значения. Это верно даже в средах с ограниченными ресурсами, таких как Lambda. [Этот пост](https://medium.com/@adtanasa/size-is-almost-all-that-matters-for-optimizing-aws-lambda-cold-starts-cad54f65cbb) сравнивает время холодного старта для бандлов различных размеров. Вот часть результатов:

| Размер бандла | Время холодного старта Lambda |
|-------------|----------------|
| `1kb` | `171ms` |
| `17kb` (размер обычного Zod, сжатого gzip) | `171.6ms` (интерполировано) |
| `128kb` | `176ms` |
| `256kb` | `182ms` |
| `512kb` | `279ms` |
| `1mb` | `557ms` |

Минимальное время холодного старта для ничтожно малого бандла в `1kb` — `171ms`. Следующий протестированный размер бандла — `128kb`, который добавил всего `5ms`. В gzip-сжатом виде размер бандла всего обычного Zod составляет примерно `17kb`, что соответствовало бы увеличению времени запуска на `0.6ms`.

### Скорость интернета

Как правило, время кругового обхода до сервера (round trip time, `100-200ms`) намного превышает время, необходимое для загрузки дополнительных `10kb`. Только на медленных 3G-соединениях (менее `1Mbps`) время загрузки дополнительных `10kb` становится более значимым. Если вы не оптимизируете специально для пользователей в сельских или развивающихся регионах, ваше время, скорее всего, лучше потратить на оптимизацию чего-то другого.

## `ZodMiniType`

Все схемы Zod Mini наследуют базовый класс `z.ZodMiniType`, который, в свою очередь, наследует `z.core.$ZodType` из [`zod/v4/core`](https://zod.dev/packages/core). Хотя этот класс реализует гораздо меньше методов, чем `ZodType` в `zod`, некоторые особенно полезные методы остаются.


### `.parse`

Это очевидный метод. Все схемы Zod Mini реализуют те же методы разбора (parse), что и `zod`.

```ts
import * as z from "zod/mini"

const mySchema = z.string();

mySchema.parse('asdf')
await mySchema.parseAsync('asdf')
mySchema.safeParse('asdf')
await mySchema.safeParseAsync('asdf')
```

### `.check()`

В обычном Zod для выполнения распространённых проверок есть выделенные методы в подклассах схем:

```ts
import * as z from "zod";

z.string()
  .min(5)
  .max(10)
  .refine(val => val.includes("@"))
  .trim()
```

В Zod Mini такие методы не реализованы. Вместо этого вы передаёте эти проверки в схемы с помощью метода `.check()`:

```ts
import * as z from "zod/mini"

z.string().check(
  z.minLength(5), 
  z.maxLength(10),
  z.refine(val => val.includes("@")),
  z.trim()
);
```

Реализованы следующие проверки. Некоторые из этих проверок применимы только к схемам определённых типов (например, к строкам или числам). Все API типобезопасны; TypeScript не позволит добавить в схему неподдерживаемую проверку.

```ts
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
z.property(key, schema);
z.mime(value);

// custom checks
z.refine()
z.check()   // replaces .superRefine()

// mutations (these do not change the inferred types)
z.overwrite(value => newValue);
z.normalize();
z.trim();
z.toLowerCase();
z.toUpperCase();

// metadata (registers schema in z.globalRegistry)
z.meta({ title: "...", description: "..." });
z.describe("...");
```

### `.register()`

Для регистрации схемы в [реестре](https://zod.dev/metadata#registries).

```ts
const myReg = z.registry<{title: string}>();

z.string().register(myReg, { title: "My cool string schema" });
```

### `.brand()`

Для *брендирования* (branding) схемы. Подробнее см. документацию [Branded types](https://zod.dev/api#branded-types).

```ts
import * as z from "zod/mini"

const USD = z.string().brand("USD");
```


### `.clone(def)`

Возвращает идентичную копию текущей схемы, используя переданный `def`.

```ts
const mySchema = z.string()

mySchema.clone(mySchema._zod.def);
```

## Отсутствие локали по умолчанию

Обычный Zod автоматически загружает английскую (`en`) локаль, а Zod Mini — нет. Это уменьшает размер бандла в сценариях, когда сообщения об ошибках не нужны, локализованы на язык, отличный от английского, или иным образом настроены.

Это означает, что по умолчанию свойство `message` всех проблем (issue) будет просто содержать `"Invalid input"`. Чтобы загрузить английскую локаль:

```ts
import * as z from "zod/mini"
import { en } from "zod/locales";

z.config(en());
```

Подробнее о локализации см. документацию [Locales](https://zod.dev/error-customization#internationalization).

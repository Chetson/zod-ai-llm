---
title: "JSON Schema"
description: "Преобразование схем Zod в JSON Schema и обратно, настройка конвертации и реестры."
source: "https://zod.dev/json-schema"
category: "integrations"
tags:
  - zod
  - json-schema
  - conversion
---

> **Примечание.** Начиная с версии `zod@4.0`, Zod поддерживает нативное преобразование в [JSON Schema](https://json-schema.org/). JSON Schema — это стандарт описания структуры JSON (с помощью JSON). Он широко используется в определениях [OpenAPI](https://www.openapis.org/) и при задании [структурированных выводов](https://platform.openai.com/docs/guides/structured-outputs?api-mode=chat) для ИИ.

## `z.fromJSONSchema()`

> **Важно.** **Экспериментально.** Функция `z.fromJSONSchema()` является экспериментальной и не считается частью стабильного API Zod. В будущих версиях её реализация, вероятно, изменится.

Zod предоставляет `z.fromJSONSchema()` для преобразования JSON Schema в схему Zod.

```ts
import * as z from "zod";

const jsonSchema = {
  type: "object",
  properties: {
    name: { type: "string" },
    age: { type: "number" },
  },
  required: ["name", "age"],
};

const zodSchema = z.fromJSONSchema(jsonSchema);
```

## `z.toJSONSchema()`

Чтобы преобразовать схему Zod в JSON Schema, используйте функцию `z.toJSONSchema()`.

```ts
import * as z from "zod";

const schema = z.object({
  name: z.string(),
  age: z.number(),
});

z.toJSONSchema(schema)
// => {
//   type: 'object',
//   properties: { name: { type: 'string' }, age: { type: 'number' } },
//   required: [ 'name', 'age' ],
//   additionalProperties: false,
// }
```

Все схемы и проверки преобразуются в ближайший эквивалент JSON Schema. Некоторые типы не имеют аналога и не могут быть разумно представлены. Подробнее о том, как обрабатывать такие случаи, см. раздел [`unrepresentable`](#unrepresentable) ниже.

```ts
z.bigint(); // ❌
z.int64(); // ❌
z.symbol(); // ❌
z.undefined(); // ❌
z.void(); // ❌
z.date(); // ❌
z.map(); // ❌
z.set(); // ❌
z.transform(); // ❌
z.nan(); // ❌
z.custom(); // ❌
z.number().multipleOf(0); // ❌ the divisor must be finite and non-zero
```

Второй аргумент позволяет настроить логику преобразования.

```ts
z.toJSONSchema(schema, {
  // ...params
})
```

Ниже приведена краткая справка по каждому поддерживаемому параметру. Каждый из них подробнее объясняется далее.

```ts
interface ToJSONSchemaParams {
  /** The JSON Schema version to target.
   * - `"draft-2020-12"` — Default. JSON Schema Draft 2020-12
   * - `"draft-07"` — JSON Schema Draft 7
   * - `"draft-04"` — JSON Schema Draft 4
   * - `"openapi-3.0"` — OpenAPI 3.0 Schema Object */
  target?:
    | "draft-04"
    | "draft-4"
    | "draft-07"
    | "draft-7"
    | "draft-2020-12"
    | "openapi-3.0"
    | ({} & string)
    | undefined;

  /** A registry used to look up metadata for each schema. 
   * Any schema with an `id` property will be extracted as a $def. */
  metadata?: $ZodRegistry<Record<string, any>>;

  /** How to handle unrepresentable types.
   * - `"throw"` — Default. Unrepresentable types throw an error
   * - `"any"` — Unrepresentable types become `{}`
   * - A function — returns the JSON Schema to use, or `"any"`/`"throw"` */
  unrepresentable?:
    | "throw"
    | "any"
    | ((ctx: {
        zodSchema: $ZodTypes;
        path: (string | number)[];
        message: string;
      }) => JSONSchema | "throw" | "any" | undefined);

  /** How to handle cycles.
   * - `"ref"` — Default. Cycles will be broken using $defs
   * - `"throw"` — Cycles will throw an error if encountered */
  cycles?: "ref" | "throw";

  /* How to handle reused schemas.
   * - `"inline"` — Default. Reused schemas will be inlined
   * - `"ref"` — Reused schemas will be extracted as $defs */
  reused?: "ref" | "inline";

  /** A function used to convert `id` values to URIs to be used in *external* $refs.
   *
   * Default is `(id) => id`.
   */
  uri?: (id: string) => string;
}
```

### `io`

Некоторые типы схем имеют разные типы ввода и вывода, например `ZodPipe`, `ZodDefault` и приведённые примитивы (coerced primitives). По умолчанию результат `z.toJSONSchema` представляет *тип вывода*; используйте `"io": "input"`, чтобы вместо него извлечь тип ввода.

```ts
const mySchema = z.string().transform(val => val.length).pipe(z.number());
// ZodPipe

const jsonSchema = z.toJSONSchema(mySchema); 
// => { type: "number" }

const jsonSchema = z.toJSONSchema(mySchema, { io: "input" }); 
// => { type: "string" }
```

### `target`

Чтобы задать целевую версию JSON Schema, используйте параметр `target`. По умолчанию Zod ориентируется на Draft 2020-12.

```ts
z.toJSONSchema(schema, { target: "draft-07" });
z.toJSONSchema(schema, { target: "draft-2020-12" });
z.toJSONSchema(schema, { target: "draft-04" });
z.toJSONSchema(schema, { target: "openapi-3.0" });
```

### `metadata`

> Если вы ещё не читали, ознакомьтесь со страницей [Metadata and registries](https://zod.dev/metadata), чтобы понять, как в Zod хранятся метаданные.

В Zod метаданные хранятся в реестрах (registry). Zod экспортирует глобальный реестр `z.globalRegistry`, который можно использовать для хранения таких распространённых полей метаданных, как `id`, `title`, `description` и `examples`.

**Zod**

```ts
import * as z from "zod";

// `.meta()` is a convenience method for registering a schema in `z.globalRegistry`
const emailSchema = z.string().meta({ 
  title: "Email address",
  description: "Your email address",
});

z.toJSONSchema(emailSchema);
// => { type: "string", title: "Email address", description: "Your email address", ... } 
```

**Zod Mini**

```ts
import * as z from "zod";

// `.meta()` is a convenience method for registering a schema in `z.globalRegistry`
const emailSchema = z.string().register(z.globalRegistry, { 
  title: "Email address",
  description: "Your email address",
});

z.toJSONSchema(emailSchema);
// => { type: "string", title: "Email address", description: "Your email address", ... } 
```

Все поля метаданных копируются в итоговую JSON Schema.

```ts
const schema = z.string().meta({
  whatever: 1234
});

z.toJSONSchema(schema);
// => { type: "string", whatever: 1234 }
```

Метаданные имеют приоритет над ключевыми словами, которые генерирует Zod.

```ts
z.toJSONSchema(z.string().meta({ type: "number" }));
// => { type: "number" }

z.toJSONSchema(z.date().meta({ type: "string", format: "date-time" }), { unrepresentable: "any" });
// => { type: "string", format: "date-time" }
```

Чтобы полностью отбросить метаданные, передайте пустой реестр: `z.toJSONSchema(schema, { metadata: z.registry() })`. Чтобы изменить сгенерированную схему, используйте [`override`](#override).

### `unrepresentable`

Следующие API невозможно представить в JSON Schema. По умолчанию Zod выбросит ошибку, если они встретятся. Попытка преобразования в JSON Schema некорректна; вам следует изменить свои схемы, так как у них нет эквивалента в JSON. Если встретится что-либо из перечисленного, будет выброшена ошибка.

```ts
z.bigint(); // ❌
z.int64(); // ❌
z.symbol(); // ❌
z.undefined(); // ❌
z.void(); // ❌
z.date(); // ❌
z.map(); // ❌
z.set(); // ❌
z.transform(); // ❌
z.nan(); // ❌
z.custom(); // ❌
z.number().multipleOf(0); // ❌ the divisor must be finite and non-zero
```

По умолчанию Zod выбросит ошибку, если встретится что-либо из перечисленного.

```ts
z.toJSONSchema(z.bigint());
// => throws Error
```

Вы можете изменить это поведение, установив параметр `unrepresentable` в `"any"`. Тогда любой непредставимый тип будет преобразован в `{}` (эквивалент `unknown` в JSON Schema), а непредставимая проверка будет удалена из схемы, которая её содержит.

```ts
z.toJSONSchema(z.bigint(), { unrepresentable: "any" });
// => {}

z.toJSONSchema(z.number().multipleOf(0), { unrepresentable: "any" });
// => { type: "number" }
```

Чтобы решать каждый случай отдельно, передайте вместо этого функцию. Она вызывается для каждой встреченной непредставимой схемы. Верните JSON Schema, которую нужно использовать вместо неё, `"any"` или `"throw"` (значение по умолчанию, если вы ничего не возвращаете).

```ts
z.toJSONSchema(z.object({ createdAt: z.date(), id: z.bigint() }), {
  unrepresentable: ({ zodSchema }) =>
    zodSchema._zod.def.type === "date" ? { type: "string", format: "date-time" } : "throw",
});
// => throws Error (BigInt cannot be represented in JSON Schema)
```

Обработчик также получает `path` схемы и `message`, которую выбросил бы Zod; любая выброшенная им ошибка распространяется дальше, так что вы можете сообщать о непредставимых типах своими словами.

```ts
z.toJSONSchema(schema, {
  unrepresentable: ({ path, message }) => {
    throw new Error(`${message} (at /${path.join("/")})`);
  },
});
```

Две схемы могут иметь общий `zodSchema`, но не общий `message`: элемент `undefined` и элемент `bigint` одного и того же литерала оба приходят как этот литерал, поэтому различайте их по `message`.

Значение, заданное по умолчанию (*default value*), которое нельзя сериализовать в JSON, проходит через тот же обработчик — в виде схемы `.default()`. При `"any"` значение по умолчанию отбрасывается, а остальная часть схемы выводится как обычно; верните JSON Schema, чтобы задать своё значение.

```ts
z.toJSONSchema(z.bigint().default(0n), {
  unrepresentable: ({ zodSchema }) => {
    const def = zodSchema._zod.def;
    if (def.type === "bigint") return { type: "integer", format: "int64" };
    if (def.type === "default") return { default: String(def.defaultValue) };
    return "throw";
  },
});
// => { type: "integer", format: "int64", default: "0" }
```

Возврат JSON Schema для литерала заменяет весь литерал, отбрасывая его представимые элементы: `z.literal(["a", 1n])` превращается ровно в то, что вы вернули, и `"a"` исчезает. Верните вместо этого `"any"`, чтобы сохранить существующее поведение для каждого значения.

### `cycles`

Как обрабатывать циклы. Если при обходе схемы `z.toJSONSchema()` встречает цикл, он будет представлен с помощью `$ref`.

```ts
const User = z.object({
  name: z.string(),
  get friend() {
    return User;
  },
});

z.toJSONSchema(User);
// => {
//   type: 'object',
//   properties: { name: { type: 'string' }, friend: { '$ref': '#' } },
//   required: [ 'name', 'friend' ],
//   additionalProperties: false,
// }
```

Если вместо этого вы хотите выбрасывать ошибку, установите параметр `cycles` в `"throw"`.

```ts
z.toJSONSchema(User, { cycles: "throw" });
// => throws Error
```

### `reused`

Как обрабатывать схемы, которые встречаются в одной и той же схеме несколько раз. По умолчанию Zod встраивает такие схемы напрямую.

```ts
const name = z.string();
const User = z.object({
  firstName: name,
  lastName: name,
});

z.toJSONSchema(User);
// => {
//   type: 'object',
//   properties: { 
//     firstName: { type: 'string' }, 
//     lastName: { type: 'string' } 
//   },
//   required: [ 'firstName', 'lastName' ],
//   additionalProperties: false,
// }
```

Вместо этого можно установить параметр `reused` в `"ref"`, чтобы извлечь такие схемы в `$defs`.

```ts
z.toJSONSchema(User, { reused: "ref" });
// => {
//   type: 'object',
//   properties: {
//     firstName: { '$ref': '#/$defs/__schema0' },
//     lastName: { '$ref': '#/$defs/__schema0' }
//   },
//   required: [ 'firstName', 'lastName' ],
//   additionalProperties: false,
//   '$defs': { __schema0: { type: 'string' } }
// }
```

### `override`

Чтобы задать собственную логику переопределения, используйте `override`. Предоставляемый колбэк имеет доступ к исходной схеме Zod и JSON Schema по умолчанию. *Эта функция должна напрямую изменять `ctx.jsonSchema`.*

```ts
const mySchema = /* ... */
z.toJSONSchema(mySchema, {
  override: (ctx)=>{
    ctx.zodSchema; // the original Zod schema
    ctx.jsonSchema; // the default JSON Schema

    // directly modify
    ctx.jsonSchema.whatever = "sup";
  }
});
```

Учтите, что непредставимые типы выбросят `Error` до вызова этой функции. Чтобы представить один из них, используйте [`unrepresentable`](#unrepresentable) — обработчик там подставляет тип, не отключая ошибку для остальных. Установка `unrepresentable: "any"` вместе с `override` тоже работает, но стирает каждый непредставимый тип.

```ts
// support z.date() as ISO datetime strings
const result = z.toJSONSchema(z.date(), {
  unrepresentable: "any",
  override: (ctx) => {
    const def = ctx.zodSchema._zod.def;
    if(def.type ==="date"){
      ctx.jsonSchema.type = "string";
      ctx.jsonSchema.format = "date-time";
    }
  },
});
```

## Преобразование (conversion)

Ниже приведены дополнительные сведения о логике преобразования Zod в JSON Schema.

### Строковые форматы

Zod преобразует следующие типы схем в эквивалентный `format` JSON Schema:

```ts
// Supported via `format`
z.email(); // => { type: "string", format: "email" }
z.iso.datetime(); // => { type: "string", format: "date-time" }
z.iso.date(); // => { type: "string", format: "date" }
z.iso.duration(); // => { type: "string", format: "duration" }
z.ipv4(); // => { type: "string", format: "ipv4" }
z.ipv6(); // => { type: "string", format: "ipv6" }
z.uuid(); // => { type: "string", format: "uuid" }
z.guid(); // => { type: "string", format: "uuid" }
z.url(); // => { type: "string", format: "uri" }
```

Варианты `z.iso.datetime()` с `local: true` и `precision: -1` откатываются к `pattern`, так как `date-time` по RFC 3339 требует и смещения, и секунд.

Эти схемы поддерживаются через `contentEncoding`:

```ts
z.base64(); // => { type: "string", contentEncoding: "base64" }
```

Все остальные строковые форматы поддерживаются через `pattern`:

```ts
z.iso.time();
z.base64url();
z.cuid();
z.emoji();
z.nanoid();
z.cuid2();
z.ulid();
z.cidrv4();
z.cidrv6();
z.mac();
z.currencyCode();
```

### Числовые типы

Zod преобразует следующие числовые типы в JSON Schema:

```ts
// number
z.number(); // => { type: "number" }
z.float32(); // => { type: "number", exclusiveMinimum: ..., exclusiveMaximum: ... }
z.float64(); // => { type: "number", exclusiveMinimum: ..., exclusiveMaximum: ... }

// integer
z.int(); // => { type: "integer" }
z.int32(); // => { type: "integer", exclusiveMinimum: ..., exclusiveMaximum: ... }
```

### Схемы объектов

По умолчанию схемы `z.object()` содержат `additionalProperties: "false"`. Это точное отражение поведения Zod по умолчанию, поскольку обычная схема `z.object()` отбрасывает дополнительные свойства.

```ts
import * as z from "zod";

const schema = z.object({
  name: z.string(),
  age: z.number(),
});

z.toJSONSchema(schema)
// => {
//   type: 'object',
//   properties: { name: { type: 'string' }, age: { type: 'number' } },
//   required: [ 'name', 'age' ],
//   additionalProperties: false,
// }
```

При преобразовании в JSON Schema в режиме `"input"` параметр `additionalProperties` не устанавливается. Дополнительные сведения см. в [документации по `io`](#io).

```ts
import * as z from "zod";

const schema = z.object({
  name: z.string(),
  age: z.number(),
});

z.toJSONSchema(schema, { io: "input" });
// => {
//   type: 'object',
//   properties: { name: { type: 'string' }, age: { type: 'number' } },
//   required: [ 'name', 'age' ],
// }
```

Для сравнения:

- `z.looseObject()` *никогда* не устанавливает `additionalProperties: false`
- `z.strictObject()` *всегда* устанавливает `additionalProperties: false`

### Схемы файлов

Zod преобразует `z.file()` в следующую удобную для OpenAPI схему:

```ts
z.file();
// => { type: "string", format: "binary", contentEncoding: "binary" }
```

Проверки размера и MIME-типа также представляются:

```ts
z.file().min(1).max(1024 * 1024).mime("image/png");
// => {
//   type: "string",
//   format: "binary",
//   contentEncoding: "binary",
//   contentMediaType: "image/png",
//   minLength: 1,
//   maxLength: 1048576,
// }
```

### Допустимость `null` (nullability)

Zod преобразует `z.null()` в `{ type: "null" }` в JSON Schema.

```ts
z.null();
// => { type: "null" }
```

Обратите внимание, что `z.undefined()` непредставим в JSON Schema (см. [ниже](#unrepresentable)).

Аналогично, `nullable` добавляет `"null"` к набору допустимых типов. Внутренние схемы, которые нельзя записать как простой тип, откатываются к `anyOf`:

```ts
z.nullable(z.string());
// => { type: ["string", "null"] }

z.nullable(z.string().min(5));
// => { anyOf: [{ type: "string", minLength: 5 }, { type: "null" }] }
```

Опциональные схемы представляются как есть, хотя и снабжаются аннотацией `optional`.

```ts
z.optional(z.string());
// => { type: "string" }
```

## Реестры (registries)

Передача схемы в `z.toJSONSchema()` вернёт *самодостаточную* JSON Schema.

В других случаях у вас может быть набор схем Zod, который вы хотели бы представить несколькими связанными друг с другом JSON Schema — возможно, чтобы записать их в файлы `.json` и отдавать с веб-сервера.

```ts
import * as z from "zod";

const User = z.object({
  name: z.string(),
  get posts(){
    return z.array(Post);
  }
});

const Post = z.object({
  title: z.string(),
  content: z.string(),
  get author(){
    return User;
  }
});

z.globalRegistry.add(User, {id: "User"});
z.globalRegistry.add(Post, {id: "Post"});
```

Чтобы добиться этого, вы можете передать [реестр](https://zod.dev/metadata#registries) в `z.toJSONSchema()`.

> **Важно.** У всех схем должно быть зарегистрированное свойство `id` в реестре! Любые схемы без `id` будут проигнорированы.

```ts
z.toJSONSchema(z.globalRegistry);
// => {
//   schemas: {
//     User: {
//       id: 'User',
//       type: 'object',
//       properties: {
//         name: { type: 'string' },
//         posts: { type: 'array', items: { '$ref': 'Post' } }
//       },
//       required: [ 'name', 'posts' ],
//       additionalProperties: false,
//     },
//     Post: {
//       id: 'Post',
//       type: 'object',
//       properties: {
//         title: { type: 'string' },
//         content: { type: 'string' },
//         author: { '$ref': 'User' }
//       },
//       required: [ 'title', 'content', 'author' ],
//       additionalProperties: false,
//     }
//   }
// }
```

По умолчанию URI в `$ref` — это простые относительные пути вроде `"User"`. Чтобы сделать их абсолютными URI, используйте параметр `uri`. Он ожидает функцию, которая преобразует `id` в полный URI.

```ts
z.toJSONSchema(z.globalRegistry, {
  uri: (id) => `https://example.com/${id}.json`
});
// => {
//   schemas: {
//     User: {
//       id: 'User',
//       type: 'object',
//       properties: {
//         name: { type: 'string' },
//         posts: {
//           type: 'array',
//           items: { '$ref': 'https://example.com/Post.json' }
//         }
//       },
//       required: [ 'name', 'posts' ],
//       additionalProperties: false,
//     },
//     Post: {
//       id: 'Post',
//       type: 'object',
//       properties: {
//         title: { type: 'string' },
//         content: { type: 'string' },
//         author: { '$ref': 'https://example.com/User.json' }
//       },
//       required: [ 'title', 'content', 'author' ],
//       additionalProperties: false,
//     }
//   }
// }
```

---
title: "Метаданные и реестры"
description: "Прикрепление и обработка метаданных схем Zod, глобальные и пользовательские реестры."
source: "https://zod.dev/metadata"
category: "integrations"
tags:
  - zod
  - metadata
  - registry
---

Часто бывает полезно связать схему с дополнительными *метаданными* — для документации, генерации кода, структурированных выводов ИИ, валидации форм и других целей.

## Реестры

Метаданные в Zod обрабатываются через *реестры* (registries). Реестр — это коллекция схем, каждая из которых связана с некоторыми *строго типизированными* (strongly-typed) метаданными. Чтобы создать простой реестр:

```ts
import * as z from "zod";

const myRegistry = z.registry<{ description: string }>();
```

Чтобы зарегистрировать схему в этом реестре, найти её или удалить:

```ts
const mySchema = z.string();

myRegistry.add(mySchema, { description: "A cool schema!"});
myRegistry.has(mySchema); // => true
myRegistry.get(mySchema); // => { description: "A cool schema!" }
myRegistry.remove(mySchema);
myRegistry.clear(); // wipe registry
```

TypeScript следит за тем, чтобы метаданные каждой схемы соответствовали **типу метаданных** (metadata type) реестра.

```ts
myRegistry.add(mySchema, { description: "A cool schema!" }); // ✅
myRegistry.add(mySchema, { description: 123 }); // ❌
```

> **Особая обработка `id`** — реестры Zod особым образом обрабатывают свойство `id`. Если несколько схем зарегистрированы с одним и тем же значением `id`, будет выброшена ошибка (`Error`). Это верно для всех реестров, включая глобальный реестр.

### `.register()`

> **Примечание.** Этот метод особенный тем, что он не возвращает новую схему; вместо этого он возвращает исходную схему. Ни один другой метод Zod так не делает! Сюда же относятся `.meta()` и `.describe()` (описаны ниже), которые возвращают новый экземпляр.

Схемы предоставляют метод `.register()`, чтобы удобнее добавлять их в реестр.

```ts
const mySchema = z.string();

mySchema.register(myRegistry, { description: "A cool schema!" });
// => mySchema
```

Это позволяет определять метаданные «встроенно» (inline) прямо в схемах.

```ts
const mySchema = z.object({
  name: z.string().register(myRegistry, { description: "The user's name" }),
  age: z.number().register(myRegistry, { description: "The user's age" }),
})
```

> **Примечание.** Если реестр определён без типа метаданных, его можно использовать как обобщённую «коллекцию», метаданные не обязательны.

```ts
const myRegistry = z.registry();

myRegistry.add(z.string());
myRegistry.add(z.number());
```

## Метаданные

### `z.globalRegistry`

Для удобства Zod предоставляет глобальный реестр (`z.globalRegistry`), который можно использовать для хранения метаданных для генерации JSON Schema или других целей. Он принимает следующие метаданные:

```ts
export interface GlobalMeta {
  id?: string ;
  title?: string ;
  description?: string;
  deprecated?: boolean;
  [k: string]: unknown;
}
```

Чтобы зарегистрировать метаданные в `z.globalRegistry` для схемы:

```ts
import * as z from "zod";

const emailSchema = z.email().register(z.globalRegistry, { 
  id: "email_address",
  title: "Email address",
  description: "Your email address",
  examples: ["first.last@example.com"]
});
```

Чтобы глобально дополнить интерфейс `GlobalMeta`, используйте [*объединение объявлений*](https://www.typescriptlang.org/docs/handbook/declaration-merging.html) (declaration merging). Добавьте следующее в любом месте вашей кодовой базы. Распространённая практика — создать файл `zod.d.ts` в корне проекта.

```ts
declare module "zod" {
  interface GlobalMeta {
    // add new fields here
    examples?: unknown[];
  }
}

// forces TypeScript to consider the file a module
export {}
```

### `.meta()`

Для более удобного подхода используйте метод `.meta()`, чтобы зарегистрировать схему в `z.globalRegistry`.

**Zod**

```ts
const emailSchema = z.email().meta({ 
  id: "email_address",
  title: "Email address",
  description: "Please enter a valid email address",
});
```

**Zod Mini**

```ts
const emailSchema = z.email().check(
  z.meta({ 
    id: "email_address",
    title: "Email address",
    description: "Please enter a valid email address",
  })
);
```

Вызов `.meta()` без аргумента *извлечёт* метаданные для схемы.

```ts
emailSchema.meta();
// => { id: "email_address", title: "Email address", ... }
```

Метаданные связаны с *конкретным экземпляром схемы.* Это важно помнить, особенно учитывая, что методы Zod иммутабельны — они всегда возвращают новый экземпляр.

```ts
const A = z.string().meta({ description: "A cool string" });
A.meta(); // => { description: "A cool string" }

const B = A.refine(_ => true);
B.meta(); // => undefined
```

### `.describe()`

> **Примечание.** Метод `.describe()` остаётся доступным, но рекомендуемый подход — `.meta()`.

Метод `.describe()` — это сокращение для регистрации схемы в `z.globalRegistry` только с полем `description`.

**Zod**

```ts
const emailSchema = z.email();
emailSchema.describe("An email address");

// equivalent to
emailSchema.meta({ description: "An email address" });
```

**Zod Mini**

```ts
const emailSchema = z.email().check(z.describe("An email address"));

// equivalent to
z.email().check(z.meta({ description: "An email address" }));
```

## Пользовательские реестры

Вы уже видели простой пример пользовательского реестра:

```ts
import * as z from "zod";

const myRegistry = z.registry<{ description: string };>();
```

Давайте рассмотрим более продвинутые паттерны.

### Ссылка на выведенные типы

Часто бывает полезно, чтобы тип метаданных ссылался на *выведенный тип* (inferred type) схемы. Например, вы можете захотеть, чтобы поле `examples` содержало примеры выходных данных схемы.

```ts
import * as z from "zod";

type MyMeta = { examples: z.$output[] };
const myRegistry = z.registry<MyMeta>();

myRegistry.add(z.string(), { examples: ["hello", "world"] });
myRegistry.add(z.number(), { examples: [1, 2, 3] });
```

Специальный символ `z.$output` — это ссылка на выведенный выходной тип схемы (`z.infer<typeof schema>`). Аналогично можно использовать `z.$input`, чтобы сослаться на входной тип.

### Ограничение типов схем

Передайте второй обобщённый параметр (generic) в `z.registry()`, чтобы ограничить типы схем, которые можно добавить в реестр. Этот реестр принимает только строковые схемы.

```ts
import * as z from "zod";

const myRegistry = z.registry<{ description: string }, z.ZodString>();

myRegistry.add(z.string(), { description: "A number" }); // ✅
myRegistry.add(z.number(), { description: "A number" }); // ❌ 
//             ^ 'ZodNumber' is not assignable to parameter of type 'ZodString' 
```

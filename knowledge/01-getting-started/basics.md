---
title: "Базовое использование"
description: "Определение схем, разбор данных, обработка ошибок и вывод типов в Zod."
source: "https://zod.dev/basics"
category: "getting-started"
tags:
  - zod
  - basics
  - parsing
  - type-inference
---

Эта страница познакомит вас с основами создания схем, разбора данных и использования выведенных типов. Полную документацию по API схем Zod см. в разделе [Определение схем](https://zod.dev/api).

## Определение схемы

Прежде чем начать, нужно определить схему. В рамках этого руководства мы будем использовать простую схему объекта.

**Zod**

```ts
import * as z from "zod"; 

const Player = z.object({ 
  username: z.string(),
  xp: z.number()
});
```

**Zod Mini**

```ts
import * as z from "zod/mini"

const Player = z.object({ 
  username: z.string(),
  xp: z.number()
});
```

## Разбор данных

Для любой схемы Zod используйте `.parse`, чтобы проверить входные данные. Если данные валидны, Zod возвращает строго типизированную *глубокую копию* (deep clone) входных данных.

```ts
Player.parse({ username: "billie", xp: 100 }); 
// => returns { username: "billie", xp: 100 }
```

> **Примечание.** Если ваша схема использует некоторые асинхронные API, такие как `async` [уточнения (refinements)](https://zod.dev/api#refinements) или [преобразования (transforms)](https://zod.dev/api#transforms), вам нужно использовать метод `.parseAsync()`.
>
> ```ts
> await Player.parseAsync({ username: "billie", xp: 100 }); 
> ```

## Обработка ошибок

Если проверка завершается ошибкой, метод `.parse()` выбрасывает экземпляр `ZodError` с подробной информацией о проблемах валидации.

**Zod**

```ts
try {
  Player.parse({ username: 42, xp: "100" });
} catch(error){
  if(error instanceof z.ZodError){
    error.issues; 
    /* [
      {
        expected: 'string',
        code: 'invalid_type',
        path: [ 'username' ],
        message: 'Invalid input: expected string, received number'
      },
      {
        expected: 'number',
        code: 'invalid_type',
        path: [ 'xp' ],
        message: 'Invalid input: expected number, received string'
      }
    ] */
  }
}
```

**Zod Mini**

```ts
try {
  Player.parse({ username: 42, xp: "100" });
} catch(error){
  if(error instanceof z.core.$ZodError){
    error.issues; 
    /* [
      {
        expected: 'string',
        code: 'invalid_type',
        path: [ 'username' ],
        message: 'Invalid input'
      },
      {
        expected: 'number',
        code: 'invalid_type',
        path: [ 'xp' ],
        message: 'Invalid input'
      }
    ] */
  }
}
```

Чтобы избежать блока `try/catch`, можно использовать метод `.safeParse()`, который возвращает простой объект результата, содержащий либо успешно разобранные данные, либо `ZodError`. Тип результата — [дискриминированное объединение](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions), поэтому оба случая можно удобно обработать.

```ts
const result = Player.safeParse({ username: 42, xp: "100" });
if (!result.success) {
  result.error;   // ZodError instance
} else {
  result.data;    // { username: string; xp: number }
}
```

> **Примечание.** Если ваша схема использует некоторые асинхронные API, такие как `async` [уточнения (refinements)](https://zod.dev/api#refinements) или [преобразования (transforms)](https://zod.dev/api#transforms), вам нужно использовать метод `.safeParseAsync()`.
>
> ```ts
> await schema.safeParseAsync("hello");
> ```

Когда нужно только узнать, приемлемы ли входные данные, используйте `.validate()` — или функцию верхнего уровня `z.validate(schema, data)`, которая используется в `zod/mini`. Она возвращает логическое значение, никогда не строит ошибку и действует как защита типа (type guard) для входного типа схемы. На невалидных данных она до 16 раз быстрее, чем `.safeParse().success`.

```ts
Player.validate({ username: "billie", xp: 100 }); // true
Player.validate({ username: 42, xp: "100" });     // false
```

Используйте `.validateAsync()` для схем с асинхронными уточнениями или преобразованиями. На [скомпилированной схеме](https://zod.dev/compile) `.validate()` отвечает напрямую из скомпилированного быстрого пути.

`.validate()` также останавливается на первой ошибке, поэтому никогда не собирает проблемы. Это делает её подходящим вызовом для больших недоверенных входных данных, когда важен только ответ «да или нет». `.safeParse()` сообщает о каждой проблеме во входных данных, поэтому объём его работы растёт вместе с входными данными: миллион невалидных элементов массива порождает миллион проблем. Ограничивайте такие входные данные с помощью `.max()` или лимита размера тела запроса либо используйте `.validate()`.

## Вывод типов

Zod выводит статический тип из определений ваших схем. Этот тип можно извлечь с помощью утилиты `z.infer<>` и использовать по своему усмотрению.

```ts
const Player = z.object({ 
  username: z.string(),
  xp: z.number()
});

// extract the inferred type
type Player = z.infer<typeof Player>;

// use it in your code
const player: Player = { username: "billie", xp: 100 };
```

В некоторых случаях входной и выходной типы схемы могут различаться. Например, API `.transform()` может преобразовать входные данные из одного типа в другой. В таких случаях можно извлечь входной и выходной типы независимо:

```ts
const mySchema = z.string().transform((val) => val.length);

type MySchemaIn = z.input<typeof mySchema>;
// => string

type MySchemaOut = z.output<typeof mySchema>; // equivalent to z.infer<typeof mySchema>
// number
```

---

Теперь, когда основы рассмотрены, перейдём к API схем.

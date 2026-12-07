---
title: "Форматирование ошибок"
description: "Утилиты treeifyError, prettifyError, formatError и flattenError для представления ошибок Zod."
source: "https://zod.dev/error-formatting"
category: "errors"
tags:
  - zod
  - errors
  - formatting
---

Zod уделяет большое внимание _полноте_ и _корректности_ сообщений об ошибках. Во многих случаях полезно преобразовать `$ZodError` в более удобный формат. Zod предоставляет для этого несколько утилит.

Рассмотрим простую схему объекта.

```ts
import * as z from "zod";

const schema = z.strictObject({
  username: z.string(),
  favoriteNumbers: z.array(z.number()),
});
```

Попытка разобрать эти некорректные данные приводит к ошибке, содержащей три проблемы (issue).

```ts
const result = schema.safeParse({
  username: 1234,
  favoriteNumbers: [1234, "4567"],
  extraKey: 1234,
});

result.error!.issues;
[
  {
    expected: 'string',
    code: 'invalid_type',
    path: [ 'username' ],
    message: 'Invalid input: expected string, received number'
  },
  {
    expected: 'number',
    code: 'invalid_type',
    path: [ 'favoriteNumbers', 1 ],
    message: 'Invalid input: expected number, received string'
  },
  {
    code: 'unrecognized_keys',
    keys: [ 'extraKey' ],
    path: [],
    message: 'Unrecognized key: "extraKey"'
  }
];
```


## `z.treeifyError()`

Чтобы преобразовать («деревофицировать») эту ошибку во вложенный объект, используйте `z.treeifyError()`.


```ts
const tree = z.treeifyError(result.error);

// =>
{
  errors: [ 'Unrecognized key: "extraKey"' ],
  properties: {
    username: { errors: [ 'Invalid input: expected string, received number' ] },
    favoriteNumbers: {
      errors: [],
      items: [
        undefined,
        {
          errors: [ 'Invalid input: expected number, received string' ]
        }
      ]
    }
  }
}
```

Результат представляет собой вложенную структуру, повторяющую саму схему. Вы можете легко получить доступ к ошибкам, возникшим по определённому пути. Поле `errors` содержит сообщения об ошибках для заданного пути, а специальные свойства `properties` и `items` позволяют проходить глубже по дереву.

```ts
tree.properties?.username?.errors;
// => ["Invalid input: expected string, received number"]

tree.properties?.favoriteNumbers?.items?.[1]?.errors;
// => ["Invalid input: expected number, received string"];
```

> Обязательно используйте опциональную цепочку (`?.`), чтобы избежать ошибок при доступе к вложенным свойствам.

## `z.prettifyError()`

`z.prettifyError()` предоставляет удобочитаемое строковое представление ошибки.

```ts
const pretty = z.prettifyError(result.error);
```

Возвращается следующая строка:

```
✖ Unrecognized key: "extraKey"
✖ Invalid input: expected string, received number
  → at username
✖ Invalid input: expected number, received string
  → at favoriteNumbers[1]
```


## `z.formatError()`

> **Важно.** Устарело. Используйте вместо этого `z.treeifyError()`.

#### Показать документацию

Чтобы преобразовать ошибку во вложенный объект:

```ts
const formatted = z.formatError(result.error);

// returns:
{
  _errors: [ 'Unrecognized key: "extraKey"' ],
  username: { _errors: [ 'Invalid input: expected string, received number' ] },
  favoriteNumbers: {
    '1': { _errors: [ 'Invalid input: expected number, received string' ] },
    _errors: []
  }
}
```

Результат представляет собой вложенную структуру, повторяющую саму схему. Вы можете легко получить доступ к ошибкам, возникшим по определённому пути.

```ts
formatted?.username?._errors;
// => ["Invalid input: expected string, received number"]

formatted?.favoriteNumbers?.[1]?._errors;
// => ["Invalid input: expected number, received string"]
```

> Обязательно используйте опциональную цепочку (`?.`), чтобы избежать ошибок при доступе к вложенным свойствам.

## `z.flattenError()`

Хотя `z.treeifyError()` удобен для обхода потенциально сложной вложенной структуры, большинство схем являются *плоскими* — всего один уровень вложенности. В этом случае используйте `z.flattenError()`, чтобы получить чистый, неглубокий объект ошибок.

```ts
const flattened = z.flattenError(result.error);
// { errors: string[], properties: { [key: string]: string[] } }

{
  formErrors: [ 'Unrecognized key: "extraKey"' ],
  fieldErrors: {
    username: [ 'Invalid input: expected string, received number' ],
    favoriteNumbers: [ 'Invalid input: expected number, received string' ]
  }
}
```

Массив `formErrors` содержит все ошибки верхнего уровня (где `path` равен `[]`). Объект `fieldErrors` предоставляет массив ошибок для каждого поля схемы.

```ts
flattened.fieldErrors.username; // => [ 'Invalid input: expected string, received number' ]
flattened.fieldErrors.favoriteNumbers; // => [ 'Invalid input: expected number, received string' ]
```

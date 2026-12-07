---
title: "Уточнения (refinements)"
description: "Пользовательская валидация через refine, superRefine и check, включая асинхронные проверки и выдачу нескольких ошибок."
source: "https://zod.dev/api#refinements"
category: "api"
tags:
  - zod
  - api
  - refinements
  - validation
---

## Уточнения (refinements)

Каждая схема Zod хранит массив *уточнений* (refinements). Уточнения — это способ выполнить пользовательскую валидацию, для которой в Zod нет нативного API.

### `.refine()`

**Zod**

```ts
const myString = z.string().refine((val) => val.length <= 255);
```

**Zod Mini**

```ts
const myString = z.string().check(z.refine((val) => val.length <= 255));
```

> **Важно.** Функции-уточнения никогда не должны выбрасывать исключения. Вместо этого они должны возвращать ложное (falsy) значение, сигнализирующее о неудаче. Zod не перехватывает выброшенные ошибки.

#### `error`

Чтобы настроить сообщение об ошибке:

**Zod**

```ts
const myString = z.string().refine((val) => val.length > 8, { 
  error: "Too short!" 
});
```

**Zod Mini**

```ts
const myString = z.string().check(
  z.refine((val) => val.length > 8, { error: "Too short!" })
);
```

Опция `error` также принимает функцию, которая получает проблему (issue):

**Zod**

```ts
const myString = z.string().refine((val) => val.length > 8, {
  error: (iss) => `Too short: "${iss.input}"`
});

myString.parse("OH NO"); // ❌ Too short: "OH NO"
```

**Zod Mini**

```ts
const myString = z.string().check(
  z.refine((val) => val.length > 8, { error: (iss) => `Too short: "${iss.input}"` })
);

z.parse(myString, "OH NO"); // ❌ Too short: "OH NO"
```

#### `abort`

По умолчанию проблемы валидации (validation issues) из проверок считаются *продолжаемыми* (continuable); то есть Zod выполнит *все* проверки по порядку, даже если одна из них вызывает ошибку валидации. Обычно это желательно: так Zod может выдать как можно больше ошибок за один раз.

**Zod**

```ts
const myString = z.string()
  .refine((val) => val.length > 8, { error: "Too short!" })
  .refine((val) => val === val.toLowerCase(), { error: "Must be lowercase" });
  

const result = myString.safeParse("OH NO");
result.error?.issues;
/* [
  { "code": "custom", "message": "Too short!" },
  { "code": "custom", "message": "Must be lowercase" }
] */
```

**Zod Mini**

```ts
const myString = z.string().check(
  z.refine((val) => val.length > 8, { error: "Too short!" }),
  z.refine((val) => val === val.toLowerCase(), { error: "Must be lowercase" })
);

const result = z.safeParse(myString, "OH NO");
result.error?.issues;
/* [
  { "code": "custom", "message": "Too short!" },
  { "code": "custom", "message": "Must be lowercase" }
] */
```

Чтобы пометить конкретное уточнение как *непродолжаемое* (non-continuable), используйте параметр `abort`. Валидация прекратится, если проверка не пройдена.

**Zod**

```ts
const myString = z.string()
  .refine((val) => val.length > 8, { error: "Too short!", abort: true })
  .refine((val) => val === val.toLowerCase(), { error: "Must be lowercase", abort: true });


const result = myString.safeParse("OH NO");
result.error?.issues;
// => [{ "code": "custom", "message": "Too short!" }]
```

**Zod Mini**

```ts
const myString = z.string().check(
  z.refine((val) => val.length > 8, { error: "Too short!", abort: true }),
  z.refine((val) => val === val.toLowerCase(), { error: "Must be lowercase", abort: true })
);

const result = z.safeParse(myString, "OH NO");
result.error?.issues;
// [ { "code": "custom", "message": "Too short!" }]
```

#### `path`

Чтобы настроить путь ошибки, используйте параметр `path`. Обычно это полезно только в контексте схем объектов.

**Zod**

```ts
const passwordForm = z
  .object({
    password: z.string(),
    confirm: z.string(),
  })
  .refine((data) => data.password === data.confirm, {
    error: "Passwords don't match",
    path: ["confirm"], // path of error
  });
```

**Zod Mini**

```ts
const passwordForm = z
  .object({
    password: z.string(),
    confirm: z.string(),
  })
  .check(z.refine((data) => data.password === data.confirm, {
    error: "Passwords don't match",
    path: ["confirm"], // path of error
  }));
```

Это установит параметр `path` в соответствующей проблеме:

**Zod**

```ts
const result = passwordForm.safeParse({ password: "asdf", confirm: "qwer" });
result.error.issues;
/* [{
  "code": "custom",
  "path": [ "confirm" ],
  "message": "Passwords don't match"
}] */
```

**Zod Mini**

```ts
const result = z.safeParse(passwordForm, { password: "asdf", confirm: "qwer" });
result.error.issues;
/* [{
  "code": "custom",
  "path": [ "confirm" ],
  "message": "Passwords don't match"
}] */
```

Чтобы определить асинхронное уточнение, просто передайте `async`-функцию:

```ts
const userId = z.string().refine(async (id) => {
  // verify that ID exists in database
  return true;
});
```

> **Примечание.** Если вы используете асинхронные уточнения, для разбора данных необходимо применять метод `.parseAsync`! В противном случае Zod выбросит ошибку.

**Zod**

```ts
const result = await userId.parseAsync("abc123");
```

**Zod Mini**

```ts
const result = await z.parseAsync(userId, "abc123");
```

#### `when`

> **Примечание.** Это возможность для опытных пользователей, и её вполне можно использовать во вред так, что возрастёт вероятность неперехваченных ошибок, возникающих внутри ваших уточнений.

По умолчанию уточнения не выполняются, если уже встретились какие-либо *непродолжаемые* проблемы. Zod тщательно проверяет, что сигнатура типа значения корректна, прежде чем передавать его в любые функции-уточнения.

```ts
const schema = z.string().refine((val) => {
  return val.length > 8
});

schema.parse(1234); // invalid_type: refinement won't be executed
```

В некоторых случаях требуется более тонкий контроль над тем, когда выполняются уточнения. Например, рассмотрим такую проверку «подтверждения пароля»:

**Zod**

```ts
const schema = z
  .object({
    password: z.string().min(8),
    confirmPassword: z.string(),
    anotherField: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

schema.parse({
  password: "asdf",
  confirmPassword: "asdf",
  anotherField: 1234 // ❌ this error will prevent the password check from running
});
```

**Zod Mini**

```ts
const schema = z
  .object({
    password: z.string().check(z.minLength(8)),
    confirmPassword: z.string(),
    anotherField: z.string(),
  })
  .check(z.refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  }));

schema.parse({
  password: "asdf",
  confirmPassword: "asdf",
  anotherField: 1234 // ❌ this error will prevent the password check from running
});
```

Ошибка в `anotherField` не даст выполниться проверке подтверждения пароля, хотя эта проверка не зависит от `anotherField`. Чтобы управлять тем, когда будет выполняться уточнение, используйте параметр `when`:

**Zod**

```ts
const baseSchema = z.object({
  password: z.string().min(8),
  confirmPassword: z.string(),
  anotherField: z.string(),
});

const schema = baseSchema
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],

    // run if password & confirmPassword are valid
    when(payload) { // [!code ++]
      return baseSchema // [!code ++]
        .pick({ password: true, confirmPassword: true }) // [!code ++]
        .safeParse(payload.value).success; // [!code ++]
    },  // [!code ++]
  });

schema.parse({
  password: "asdf",
  confirmPassword: "asdf",
  anotherField: 1234 // ❌ this error will not prevent the password check from running
});
```

**Zod Mini**

```ts
const schema = z
  .object({
    password: z.string().check(z.minLength(8)),
    confirmPassword: z.string(),
    anotherField: z.string(),
  })
  .check(z.refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],

    when(payload) { // [!code ++]
      // no issues with `password` or `confirmPassword` // [!code ++]
      return payload.issues.every((iss) => { // [!code ++]
        const firstPathEl = iss.path?.[0]; // [!code ++]
        return firstPathEl !== "password" && firstPathEl !== "confirmPassword"; // [!code ++]
      }); // [!code ++]
    },  // [!code ++]
  }));

schema.parse({
  password: "asdf",
  confirmPassword: "asdf",
  anotherField: 1234 // ❌ this error will prevent the password check from running
});
```

### `.superRefine()`

Обычный API `.refine` создаёт только одну проблему с кодом ошибки `"custom"`, но `.superRefine()` позволяет создавать несколько проблем, используя любые из [внутренних типов проблем](https://github.com/colinhacks/zod/blob/main/packages/zod/src/v4/core/errors.ts) Zod.

**Zod**

```ts
const UniqueStringArray = z.array(z.string()).superRefine((val, ctx) => {
  if (val.length > 3) {
    ctx.addIssue({
      code: "too_big",
      maximum: 3,
      origin: "array",
      inclusive: true,
      message: "Too many items 😡",
      input: val,
    });
  }

  if (val.length !== new Set(val).size) {
    ctx.addIssue({
      code: "custom",
      message: `No duplicates allowed.`,
      input: val,
    });
  }
});


```

**Zod Mini**

```ts
const UniqueStringArray = z.array(z.string()).check(
  z.superRefine((val, ctx) => {
    if (val.length > 3) {
      ctx.addIssue({
        code: "too_big",
        maximum: 3,
        origin: "array",
        inclusive: true,
        message: "Too many items 😡",
        input: val,
      });
    }

    if (val.length !== new Set(val).size) {
      ctx.addIssue({
        code: "custom",
        message: `No duplicates allowed.`,
        input: val,
      });
    }
  })
);
```

### `.check()`

> **Примечание.** API `.check()` — это более низкоуровневый API, который, как правило, сложнее, чем `.superRefine()`. В производительно-чувствительных участках кода он может быть быстрее, но при этом более многословен.

#### Показать пример

API `.refine()` — это синтаксический сахар над более универсальным (и многословным) API под названием `.check()`. С его помощью можно создавать несколько проблем в одном уточнении или полностью контролировать создаваемые объекты проблем.

**Zod**

```ts
const UniqueStringArray = z.array(z.string()).check((ctx) => {
  if (ctx.value.length > 3) {
    // full control of issue objects
    ctx.issues.push({
      code: "too_big",
      maximum: 3,
      origin: "array",
      inclusive: true,
      message: "Too many items 😡",
      input: ctx.value
    });
  }

  // create multiple issues in one refinement
  if (ctx.value.length !== new Set(ctx.value).size) {
    ctx.issues.push({
      code: "custom",
      message: `No duplicates allowed.`,
      input: ctx.value,
      continue: true // make this issue continuable (default: false)
    });
  }
});
```

**Zod Mini**

```ts
const UniqueStringArray = z.array(z.string()).check((ctx) => {
  // full control of issue objects
  if (ctx.value.length > 3) {
    ctx.issues.push({
      code: "too_big",
      maximum: 3,
      origin: "array",
      inclusive: true,
      message: "Too many items 😡",
      input: ctx.value
    });
  }

// create multiple issues in one refinement
  if (ctx.value.length !== new Set(ctx.value).size) {
    ctx.issues.push({
      code: "custom",
      message: `No duplicates allowed.`,
      input: ctx.value,
      continue: true // make this issue continuable (default: false)
    });
  }
});
```

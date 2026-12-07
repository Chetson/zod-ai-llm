---
title: "Настройка ошибок"
description: "Параметр error, локальная и глобальная настройка сообщений, интернационализация и приоритет ошибок."
source: "https://zod.dev/error-customization"
category: "errors"
tags:
  - zod
  - errors
  - messages
  - i18n
---

В Zod ошибки валидации представлены экземплярами класса `z.core.$ZodError`.

> Класс `ZodError` в пакете `zod` — это подкласс, реализующий ряд дополнительных удобных методов.

Экземпляры `$ZodError` содержат массив `.issues`. Каждая проблема (issue) содержит удобочитаемое поле `message` и дополнительные структурированные метаданные о проблеме.

**Zod**

```ts
import * as z from "zod";

const result = z.string().safeParse(12); // { success: false, error: ZodError }
result.error.issues;
// [
//   {
//     expected: 'string',
//     code: 'invalid_type',
//     path: [],
//     message: 'Invalid input: expected string, received number'
//   }
// ]
```

**Zod Mini**

```ts
import * as z from "zod/mini";

const result = z.string().safeParse(12); // { success: false, error: z.core.$ZodError }
result.error.issues;
// [
//   {
//     expected: 'string',
//     code: 'invalid_type',
//     path: [],
//     message: 'Invalid input'
//   }
// ]
```

Каждая проблема содержит свойство `message` с удобочитаемым сообщением об ошибке. Сообщения об ошибках можно настраивать несколькими способами.

## Параметр `error`

Практически каждый API Zod принимает необязательное сообщение об ошибке.

```ts
z.string("Not a string!");
```

Эта пользовательская ошибка будет отображаться в свойстве `message` всех проблем валидации, порождённых этой схемой.

```ts
z.string("Not a string!").parse(12);
// ❌ throws ZodError {
//   issues: [
//     {
//       expected: 'string',
//       code: 'invalid_type',
//       path: [],
//       message: 'Not a string!'   <-- 👀 custom error message
//     }
//   ]
// }
```

Все функции `z` и методы схем принимают пользовательские ошибки.

**Zod**

```ts
z.string("Bad!");
z.string().min(5, "Too short!");
z.uuid("Bad UUID!");
z.iso.date("Bad date!");
z.array(z.string(), "Not an array!");
z.array(z.string()).min(5, "Too few items!");
z.set(z.string(), "Bad set!");
```

**Zod Mini**

```ts
z.string("Bad!");
z.string().check(z.minLength(5, "Too short!"));
z.uuid("Bad UUID!");
z.iso.date("Bad date!");
z.array(z.string(), "Bad array!");
z.array(z.string()).check(z.minLength(5, "Too few items!"));
z.set(z.string(), "Bad set!");
```

При желании вместо этого можно передать объект параметров с параметром `error`.

**Zod**

```ts
z.string({ error: "Bad!" });
z.string().min(5, { error: "Too short!" });
z.uuid({ error: "Bad UUID!" });
z.iso.date({ error: "Bad date!" });
z.array(z.string(), { error: "Bad array!" });
z.array(z.string()).min(5, { error: "Too few items!" });
z.set(z.string(), { error: "Bad set!" });
```

**Zod Mini**

```ts
z.string({ error: "Bad!" });
z.string().check(z.minLength(5, { error: "Too short!" }));
z.uuid({ error: "Bad UUID!" });
z.iso.date({ error: "Bad date!" });
z.array(z.string(), { error: "Bad array!" });
z.array(z.string()).check(z.minLength(5, { error: "Too few items!" }));
z.set(z.string(), { error: "Bad set!" });
```

Параметр `error` может дополнительно принимать функцию. Функция настройки ошибок в терминологии Zod называется **картой ошибок** (error map). Карта ошибок выполняется во время разбора (parse), если возникает ошибка валидации.

```ts
z.string({ error: ()=>`[${Date.now()}]: Validation failure.` });
```

Карта ошибок получает объект контекста, который можно использовать для настройки сообщения об ошибке в зависимости от проблемы валидации.

```ts
z.string({
  error: (iss) => iss.input === undefined ? "Field is required." : "Invalid input."
});
```

В сложных случаях объект `iss` предоставляет дополнительную информацию, которую можно использовать для настройки ошибки.

```ts
z.string({
  error: (iss) => {
    iss.code; // the issue code
    iss.input; // the input data
    iss.inst; // the schema/check that originated this issue
    iss.schema; // the schema that owns this issue
    iss.path; // the path of the error
  },
});
```

В отличие от `iss.inst`, `iss.schema` всегда является схемой, даже если проблему породила проверка. Используйте его для чтения [метаданных](https://zod.dev/metadata) схемы-владельца.

```ts
z.config({
  customError: (iss) => {
    const meta = iss.schema && z.globalRegistry.get(iss.schema);
    return `${meta?.title ?? "Field"} is invalid.`;
  },
});

z.string().min(5).meta({ title: "Password" }).safeParse("abc");
// => "Password is invalid."
```

В зависимости от используемого API могут быть доступны дополнительные свойства. Используйте автодополнение TypeScript, чтобы изучить доступные свойства.

```ts
z.string().min(5, {
  error: (iss) => {
    // ...the same as above
    iss.minimum; // the minimum value
    iss.inclusive; // whether the minimum is inclusive
    return `Password must have ${iss.minimum} characters or more`;
  },
});
```

Верните `undefined`, чтобы не настраивать сообщение об ошибке и вернуться к сообщению по умолчанию. (Точнее, Zod передаст управление следующей карте ошибок в [цепочке приоритетов](#error-precedence).) Это полезно, когда нужно выборочно настроить одни сообщения об ошибках, но не другие.

```ts
z.int64({
  error: (issue) => {
    // override too_big error message
    if (issue.code === "too_big") {
      return { message: `Value must be <${issue.maximum}` };
    }

    //  defer to default
    return undefined;
  },
});
```

## Настройка ошибок для отдельного разбора

Чтобы настроить ошибки для *отдельного разбора*, передайте карту ошибок в метод разбора:

```ts
const schema = z.string();

schema.parse(12, {
  error: iss => "per-parse custom error"
});
```

Она имеет *более низкий приоритет*, чем любые пользовательские сообщения уровня схемы.

```ts
const schema = z.string({ error: "highest priority" });
const result = schema.safeParse(12, {
  error: (iss) => "lower priority",
});

result.error.issues;
// [{ message: "highest priority", ... }]
```

Объект `iss` — это [размеченное объединение](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions) всех возможных типов проблем. Используйте свойство `code`, чтобы различать их.

> Описание всех кодов проблем Zod см. в документации [`zod/v4/core`](https://zod.dev/packages/core#issue-types).

```ts
const result = schema.safeParse(12, {
  error: (iss) => {
    if (iss.code === "invalid_type") {
      return `invalid type, expected ${iss.expected}`;
    }
    if (iss.code === "too_small") {
      return `minimum is ${iss.minimum}`;
    }
    // ...
  }
});
```

### Включение входных данных в проблемы

По умолчанию Zod не включает входные данные в проблемы. Это делается, чтобы предотвратить случайное журналирование потенциально конфиденциальных входных данных. Чтобы включить входные данные в каждую проблему, используйте флаг `reportInput`:

```ts
z.string().parse(12, {
  reportInput: true
})

// ZodError: [
//   {
//     "expected": "string",
//     "code": "invalid_type",
//     "input": 12, // 👀
//     "path": [],
//     "message": "Invalid input: expected string, received number"
//   }
// ]
```

## Глобальная настройка ошибок

Чтобы задать глобальную карту ошибок, используйте `z.config()`, чтобы установить параметр конфигурации `customError`:

```ts
z.config({
  customError: (iss) => {
    return "globally modified error";
  },
});
```

Глобальные сообщения об ошибках имеют *более низкий приоритет*, чем сообщения уровня схемы или отдельного разбора.

Объект `iss` — это [размеченное объединение](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions) всех возможных типов проблем. Используйте свойство `code`, чтобы различать их.

> Описание всех кодов проблем Zod см. в документации [`zod/v4/core`](https://zod.dev/packages/core#issue-types).

```ts
z.config({
  customError: (iss) => {
    if (iss.code === "invalid_type") {
      return `invalid type, expected ${iss.expected}`;
    }
    if (iss.code === "too_small") {
      return `minimum is ${iss.minimum}`;
    }
    // ...
  },
});
```

## Интернационализация

Для поддержки интернационализации сообщений об ошибках Zod предоставляет несколько встроенных **локалей** (locales). Они экспортируются из пакета `zod/v4/core`.

> **Примечание.** Обычная библиотека `zod` автоматически загружает локаль `en`. Zod Mini по умолчанию не загружает никакую локаль; вместо этого все сообщения об ошибках по умолчанию равны `Invalid input`.

**Zod**

```ts
import * as z from "zod";
import { en } from "zod/locales"

z.config(en());
```

**Zod Mini**

```ts
import * as z from "zod/mini"
import { en } from "zod/locales";

z.config(en());
```

Чтобы лениво загрузить локаль, рассмотрите динамический импорт:

```ts
import * as z from "zod";

async function loadLocale(locale: string) {
  const { default: locale } = await import(`zod/v4/locales/${locale}.js`);
  z.config(locale());
};

await loadLocale("fr");
```

Все локали также экспортируются как `z.locales`. Rollup и Webpack с помощью tree-shaking оставляют только используемые вами; esbuild ([evanw/esbuild#1420](https://github.com/evanw/esbuild/issues/1420)) и Turbopack — нет.

При использовании собственной функции перевода параметр `error` вызывается во время `.parse()`, а не при создании схемы, — схема, определённая один раз, подхватывает текущий язык при каждом разборе. Чтобы переводить во время рендеринга, переводите саму проблему: `code` служит ключом, а остальные свойства проблемы — значениями для интерполяции.

```ts
z.string().min(5, { error: (iss) => t("too_short", iss) }); // at parse time
result.error?.issues.map((iss) => t(iss.code, iss)); // at render time
```

### Локали

Доступны следующие локали:

- `ar` — арабский
- `az` — азербайджанский
- `be` — белорусский
- `bg` — болгарский
- `bn` — бенгальский
- `ca` — каталанский
- `ckb` — курдский (центральный)
- `cs` — чешский
- `da` — датский
- `de` — немецкий
- `el` — греческий
- `en` — английский
- `eo` — эсперанто
- `es` — испанский
- `fa` — персидский (фарси)
- `fi` — финский
- `fr` — французский
- `frCA` — канадский французский
- `gu` — гуджарати
- `he` — иврит
- `hi` — хинди
- `hr` — хорватский
- `hu` — венгерский
- `hy` — армянский
- `id` — индонезийский
- `is` — исландский
- `it` — итальянский
- `ja` — японский
- `ka` — грузинский
- `km` — кхмерский
- `kn` — каннада
- `ko` — корейский
- `lt` — литовский
- `mk` — македонский
- `ms` — малайский
- `ne` — непальский
- `nl` — нидерландский
- `nn` — норвежский нюнорск
- `no` — норвежский
- `ota` — тюрки (Türkî)
- `ps` — пушту
- `pl` — польский
- `pt` — португальский
- `ptBR` — бразильский португальский
- `ro` — румынский
- `ru` — русский
- `sk` — словацкий
- `sl` — словенский
- `sv` — шведский
- `ta` — тамильский
- `tg` — таджикский
- `th` — тайский
- `tk` — туркменский
- `tr` — турецкий
- `uk` — украинский
- `ur` — урду
- `uz` — узбекский
- `vi` — вьетнамский
- `zhCN` — упрощённый китайский
- `zhTW` — традиционный китайский
- `yo` — йоруба

## Приоритет ошибок

Ниже приведена краткая справка для определения приоритета ошибок: если определено несколько настроек ошибок, какая из них имеет приоритет? От *наивысшего к низшему*:

1. **Ошибка уровня проверки** — ошибка, определённая на отдельной проверке, которая не прошла.

  ```ts
  z.string().min(5, "Too short!");
  ```

2. **Ошибка уровня схемы** — любое сообщение об ошибке, «жёстко закодированное» в определении схемы. Оно покрывает проблемы, вызванные собственными проверками схемы, поэтому служит запасным вариантом, когда проверка не определяет собственную ошибку.

  ```ts
  z.string("Invalid name").safeParse(12);          // => "Invalid name"
  z.string("Invalid name").min(5).safeParse("ab"); // => "Invalid name"
  ```

3. **Ошибка отдельного разбора** — пользовательская карта ошибок, переданная в метод `.parse()`.

  ```ts
  z.string().parse(12, {
    error: (iss) => "My custom error"
  });
  ```

4. **Глобальная карта ошибок** — пользовательская карта ошибок, переданная в `z.config()`.

  ```ts
  z.config({
    customError: (iss) => "My custom error"
  });
  ```

5. **Карта ошибок локали** — пользовательская карта ошибок, переданная в `z.config()`.

  ```ts
  import { en } from "zod/locales";

  z.config(en());
  ```

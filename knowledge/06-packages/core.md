---
title: "Zod Core"
description: "Минимальное ядро Zod для создания собственных реализаций: схемы, интерфейсы, проверки и ошибки."
source: "https://zod.dev/packages/core"
category: "packages"
tags:
  - zod
  - packages
  - zod-core
  - internals
---

Этот подпакет экспортирует базовые классы и утилиты, которые используются в Zod и Zod Mini. Он не предназначен для прямого использования; вместо этого он рассчитан на расширение другими пакетами. В нём реализованы:

```ts
import * as z from "zod/v4/core";

// the base class for all Zod schemas
z.$ZodType;

// subclasses of $ZodType that implement common parsers
z.$ZodString
z.$ZodObject
z.$ZodArray
// ...

// the base class for all Zod checks
z.$ZodCheck;

// subclasses of $ZodCheck that implement common checks
z.$ZodCheckMinLength
z.$ZodCheckMaxLength

// the base class for all Zod errors
z.$ZodError;

// issue formats (types only)
{} as z.$ZodIssue;

// utils
z.isValidJWT(...);
```

## Схемы

Базовый класс для всех схем Zod — `$ZodType`. Он принимает два обобщённых параметра: `Output` и `Input`.

```ts
export class $ZodType<Output = unknown, Input = unknown> {
  _zod: { /* internals */}
}
```

`zod/v4/core` экспортирует ряд подклассов, которые реализуют некоторые распространённые парсеры. Объединение (union) всех подклассов, предоставляемых самим Zod, экспортируется как `z.$ZodTypes`.

```ts
export type $ZodTypes =
  | $ZodString
  | $ZodNumber
  | $ZodBigInt
  | $ZodBoolean
  | $ZodDate
  | $ZodSymbol
  | $ZodUndefined
  | $ZodNullable
  | $ZodNull
  | $ZodAny
  | $ZodUnknown
  | $ZodNever
  | $ZodVoid
  | $ZodArray
  | $ZodObject
  | $ZodUnion // $ZodDiscriminatedUnion extends this
  | $ZodIntersection
  | $ZodTuple
  | $ZodRecord
  | $ZodMap
  | $ZodSet
  | $ZodLiteral
  | $ZodEnum
  | $ZodPromise
  | $ZodLazy
  | $ZodOptional
  | $ZodDefault
  | $ZodTemplateLiteral
  | $ZodCustom
  | $ZodTransform
  | $ZodNonOptional
  | $ZodReadonly
  | $ZodNaN
  | $ZodPipe // $ZodCodec and $ZodPreprocess extend this
  | $ZodSuccess
  | $ZodCatch
  | $ZodFile;
```

#### Диаграмма наследования

Вот полная диаграмма наследования для базовых классов схем:

```txt
- $ZodType
    - $ZodString
        - $ZodStringFormat
            - $ZodGUID
            - $ZodUUID
            - $ZodEmail
            - $ZodURL
            - $ZodEmoji
            - $ZodNanoID
            - $ZodCUID
            - $ZodCUID2
            - $ZodULID
            - $ZodXID
            - $ZodKSUID
            - $ZodISODateTime
            - $ZodISODate
            - $ZodISOTime
            - $ZodISODuration
            - $ZodIPv4
            - $ZodIPv6
            - $ZodCIDRv4
            - $ZodCIDRv6
            - $ZodBase64
            - $ZodBase64URL
            - $ZodE164
            - $ZodJWT
    - $ZodNumber
        - $ZodNumberFormat
    - $ZodBigInt
        - $ZodBigIntFormat
    - $ZodBoolean
    - $ZodSymbol
    - $ZodUndefined
    - $ZodNull
    - $ZodAny
    - $ZodUnknown
    - $ZodNever
    - $ZodVoid
    - $ZodDate
    - $ZodArray
    - $ZodObject
    - $ZodUnion
        - $ZodDiscriminatedUnion
    - $ZodIntersection
    - $ZodTuple
    - $ZodRecord
    - $ZodMap
    - $ZodSet
    - $ZodEnum
    - $ZodLiteral
    - $ZodFile
    - $ZodTransform
    - $ZodOptional
    - $ZodNullable
    - $ZodDefault
    - $ZodPrefault
    - $ZodNonOptional
    - $ZodSuccess
    - $ZodCatch
    - $ZodNaN
    - $ZodPipe
        - $ZodCodec
        - $ZodPreprocess
    - $ZodReadonly
    - $ZodTemplateLiteral
    - $ZodCustom

```

## Внутреннее устройство

Все подклассы `zod/v4/core` содержат единственное свойство: `_zod`. Это свойство — объект, содержащий *внутреннее устройство* (internals) схемы. Цель — сделать `zod/v4/core` настолько расширяемым и нейтральным, насколько это возможно. Другие библиотеки могут «собрать свой собственный Zod» поверх этих классов, и `zod/v4/core` не будет загромождать интерфейс. За примерами расширения этих классов обращайтесь к реализациям `zod` и `zod/mini`.

Свойство внутреннего устройства `_zod` содержит несколько примечательных полей:

- `.def` — *определение* (definition) схемы: это объект, который вы передаёте в конструктор класса, чтобы создать экземпляр. Он полностью описывает схему и поддерживает JSON-сериализацию.
  - `.def.type` — строка, представляющая тип схемы, например `"string"`, `"object"`, `"array"` и т. д.
  - `.def.checks` — массив *проверок* (checks), которые выполняются схемой после разбора.
- `.input` — виртуальное свойство, которое «хранит» *выведенный входной тип* (inferred input type) схемы.
- `.output` — виртуальное свойство, которое «хранит» *выведенный выходной тип* (inferred output type) схемы.
- `.run()` — внутренняя реализация парсера схемы.

Если вы реализуете инструмент (например, генератор кода), которому нужно обходить схемы Zod, вы можете привести любую схему к `$ZodTypes` и использовать свойство `def`, чтобы различать эти классы.

```ts
export function walk(_schema: z.$ZodType) {
  const schema = _schema as z.$ZodTypes;
  const def = schema._zod.def;
  switch (def.type) {
    case "string": {
      // ...
      break;
    }
    case "object": {
      // ...
      break;
    }
  }
}
```

Существует ряд подклассов `$ZodString`, которые реализуют различные *строковые форматы* (string formats). Они экспортируются как `z.$ZodStringFormatTypes`.

```ts
export type $ZodStringFormatTypes =
  | $ZodGUID
  | $ZodUUID
  | $ZodEmail
  | $ZodURL
  | $ZodEmoji
  | $ZodNanoID
  | $ZodCUID
  | $ZodCUID2
  | $ZodULID
  | $ZodXID
  | $ZodKSUID
  | $ZodISODateTime
  | $ZodISODate
  | $ZodISOTime
  | $ZodISODuration
  | $ZodIPv4
  | $ZodIPv6
  | $ZodCIDRv4
  | $ZodCIDRv6
  | $ZodBase64
  | $ZodBase64URL
  | $ZodE164
  | $ZodJWT
```

## Разбор (Parsing)

Поскольку классы схем Zod Core не имеют методов, для разбора данных существуют функции верхнего уровня.

```ts
import * as z from "zod/v4/core";

const schema = new z.$ZodString({ type: "string" });
z.parse(schema, "hello");
z.safeParse(schema, "hello");
await z.parseAsync(schema, "hello");
await z.safeParseAsync(schema, "hello");
```

## Проверки (Checks)

Каждая схема Zod содержит массив *проверок* (checks). Они выполняют уточнения (refinements) после разбора (а иногда и изменения) и *не влияют* на выведенный тип.

```ts
const schema = z.string().check(z.email()).check(z.minLength(5));
// => $ZodString

schema._zod.def.checks;
// => [$ZodEmail, $ZodCheckMinLength]
```

Базовый класс для всех проверок Zod — `$ZodCheck`. Он принимает единственный обобщённый параметр `T`.

```ts
export class $ZodCheck<in T = unknown> {
  _zod: { /* internals */}
}
```

Свойство внутреннего устройства `_zod` содержит несколько примечательных полей:

- `.def` — *определение* (definition) проверки: это объект, который вы передаёте в конструктор класса, чтобы создать проверку. Он полностью описывает проверку и поддерживает JSON-сериализацию.
  - `.def.check` — строка, представляющая тип проверки, например `"min_length"`, `"less_than"`, `"string_format"` и т. д.
- `.check()` — содержит логику валидации проверки.

`zod/v4/core` экспортирует ряд подклассов, которые выполняют некоторые распространённые уточнения. Все подклассы, предоставляемые самим Zod, экспортируются как объединение (union) под названием `z.$ZodChecks`.

```ts
export type $ZodChecks =
  | $ZodCheckLessThan
  | $ZodCheckGreaterThan
  | $ZodCheckMultipleOf
  | $ZodCheckNumberFormat
  | $ZodCheckBigIntFormat
  | $ZodCheckMaxSize
  | $ZodCheckMinSize
  | $ZodCheckSizeEquals
  | $ZodCheckMaxLength
  | $ZodCheckMinLength
  | $ZodCheckLengthEquals
  | $ZodCheckProperty
  | $ZodCheckMimeType
  | $ZodCheckOverwrite
  | $ZodCheckStringFormat
```

Вы можете использовать свойство `._zod.def.check`, чтобы различать эти классы.

```ts
const check = {} as z.$ZodChecks;
const def = check._zod.def;

switch (def.check) {
  case "less_than":
  case "greater_than":
    // ...
    break;
}
```

Как и в случае с типами схем, существует ряд подклассов `$ZodCheckStringFormat`, которые реализуют различные *строковые форматы*.

```ts
export type $ZodStringFormatChecks =
  | $ZodCheckRegex
  | $ZodCheckLowerCase
  | $ZodCheckUpperCase
  | $ZodCheckIncludes
  | $ZodCheckStartsWith
  | $ZodCheckEndsWith
  | $ZodGUID
  | $ZodUUID
  | $ZodEmail
  | $ZodURL
  | $ZodEmoji
  | $ZodNanoID
  | $ZodCUID
  | $ZodCUID2
  | $ZodULID
  | $ZodXID
  | $ZodKSUID
  | $ZodISODateTime
  | $ZodISODate
  | $ZodISOTime
  | $ZodISODuration
  | $ZodIPv4
  | $ZodIPv6
  | $ZodCIDRv4
  | $ZodCIDRv6
  | $ZodBase64
  | $ZodBase64URL
  | $ZodE164
  | $ZodJWT;
```

Используйте вложенный `switch`, чтобы различать разные проверки строковых форматов.

```ts
const check = {} as z.$ZodChecks;
const def = check._zod.def;

switch (def.check) {
  case "less_than":
  case "greater_than":
  // ...
  case "string_format":
    {
      const formatCheck = check as z.$ZodStringFormatChecks;
      const formatCheckDef = formatCheck._zod.def;

      switch (formatCheckDef.format) {
        case "email":
        case "url":
          // do stuff
      }
    }
    break;
}
```

Вы заметите, что некоторые из этих *проверок* строковых форматов пересекаются с *типами* строковых форматов, описанными выше. Это потому, что эти классы реализуют одновременно интерфейсы `$ZodCheck` и `$ZodType`. То есть их можно использовать и как проверку, и как тип. В таких случаях при разборе выполняются и `._zod.parse` (парсер схемы), и `._zod.check` (валидация проверки). По сути, экземпляр добавляется в начало собственного массива `checks` (хотя на самом деле его не будет в `._zod.def.checks`).

```ts
// as a type
z.email().parse("user@example.com");

// as a check
z.string().check(z.email()).parse("user@example.com")
```

## Ошибки

Базовый класс для всех ошибок в Zod — `$ZodError`.

> По соображениям производительности `$ZodError` *не* наследует встроенный класс `Error`. Ошибки, которые выбрасывает `.parse()` и возвращает `.safeParse()`, являются экземплярами `$ZodRealError`, которые наследуют `Error`, поэтому `instanceof Error` для них возвращает `true`.

- Пакет `zod` реализует подкласс `$ZodError` под названием `ZodError` с рядом дополнительных удобных методов.
- Подпакет `zod/mini` напрямую использует `$ZodRealError`

```ts
export class $ZodError<T = unknown> implements Error {
 public issues: $ZodIssue[];
}
```

## Проблемы (Issues)

Свойство `issues` соответствует массиву объектов `$ZodIssue`. Все проблемы расширяют интерфейс `z.$ZodIssueBase`.

```ts
export interface $ZodIssueBase {
  readonly code?: string;
  readonly input?: unknown;
  readonly path: PropertyKey[];
  readonly message: string;
}
```

Zod определяет следующие подтипы проблем:

```ts
export type $ZodIssue =
  | $ZodIssueInvalidType
  | $ZodIssueTooBig
  | $ZodIssueTooSmall
  | $ZodIssueInvalidStringFormat
  | $ZodIssueNotMultipleOf
  | $ZodIssueUnrecognizedKeys
  | $ZodIssueInvalidUnion
  | $ZodIssueInvalidKey
  | $ZodIssueInvalidElement
  | $ZodIssueInvalidValue
  | $ZodIssueCustom;
```

Подробнее о каждом типе см. [в реализации](https://github.com/colinhacks/zod/blob/main/packages/zod/src/v4/core/errors.ts).

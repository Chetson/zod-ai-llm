---
title: "Числа, BigInt, булевы значения и даты"
description: "Числовые схемы, целые числа, BigInt, boolean и даты в Zod."
source: "https://zod.dev/api#numbers"
category: "api"
tags:
  - zod
  - api
  - numbers
  - bigint
  - dates
---

## Числа

Используйте `z.number()` для валидации чисел. Схема допускает любое конечное число.

```ts
const schema = z.number();

schema.parse(3.14);      // ✅
schema.parse(NaN);       // ❌
schema.parse(Infinity);  // ❌
```

Zod реализует несколько валидаций, специфичных для чисел:

**Zod**

```ts
z.number().gt(5);
z.number().gte(5);                     // alias .min(5)
z.number().lt(5);
z.number().lte(5);                     // alias .max(5)
z.number().positive();                 // alias .gt(0)
z.number().nonnegative();    
z.number().negative(); 
z.number().nonpositive(); 
z.number().multipleOf(5);              // alias .step(5)
```

**Zod Mini**

```ts
z.number().check(z.gt(5));
z.number().check(z.gte(5));            // alias .minimum(5)
z.number().check(z.lt(5));
z.number().check(z.lte(5));            // alias .maximum(5)
z.number().check(z.positive());        // alias .gt(0)
z.number().check(z.nonnegative()); 
z.number().check(z.negative()); 
z.number().check(z.nonpositive()); 
z.number().check(z.multipleOf(5));     // alias .step(5)
```

Если (по какой-то причине) вы хотите валидировать `NaN`, используйте `z.nan()`.

```ts
z.nan().parse(NaN);              // ✅
z.nan().parse("anything else");  // ❌
```

## Целые числа

Для валидации целых чисел:

```ts
z.int();     // restricts to safe integer range
z.int32();   // restrict to int32 range
```

## BigInt

Для валидации BigInt:

```ts
z.bigint();
```

Zod включает несколько валидаций, специфичных для bigint.

**Zod**

```ts
z.bigint().gt(5n);
z.bigint().gte(5n);                    // alias `.min(5n)`
z.bigint().lt(5n);
z.bigint().lte(5n);                    // alias `.max(5n)`
z.bigint().positive();                 // alias `.gt(0n)`
z.bigint().nonnegative(); 
z.bigint().negative(); 
z.bigint().nonpositive(); 
z.bigint().multipleOf(5n);             // alias `.step(5n)`
```

**Zod Mini**

```ts
z.bigint().check(z.gt(5n));
z.bigint().check(z.gte(5n));           // alias `.minimum(5n)`
z.bigint().check(z.lt(5n));
z.bigint().check(z.lte(5n));           // alias `.maximum(5n)`
z.bigint().check(z.positive());        // alias `.gt(0n)`
z.bigint().check(z.nonnegative());
z.bigint().check(z.negative());
z.bigint().check(z.nonpositive());
z.bigint().check(z.multipleOf(5n));    // alias `.step(5n)`
```

## Булевы значения

Для валидации булевых значений:

```ts
z.boolean().parse(true); // => true
z.boolean().parse(false); // => false
```

## Даты

Используйте `z.date()` для валидации экземпляров `Date`.

```ts
z.date().safeParse(new Date()); // success: true
z.date().safeParse("2022-01-12T06:15:00.000Z"); // success: false
```

Чтобы настроить сообщение об ошибке:

```ts
z.date({
  error: issue => issue.input === undefined ? "Required" : "Invalid date"
});
```

Zod предоставляет несколько валидаций, специфичных для дат.

**Zod**

```ts
z.date().min(new Date("1900-01-01"), { error: "Too old!" });
z.date().max(new Date(), { error: "Too young!" });
```

**Zod Mini**

```ts
z.date().check(z.minimum(new Date("1900-01-01"), { error: "Too old!" }));
z.date().check(z.maximum(new Date(), { error: "Too young!" }));
```

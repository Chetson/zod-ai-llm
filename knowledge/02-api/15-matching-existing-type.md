---
title: "Соответствие существующему типу"
description: "Как проверить, что схема Zod соответствует существующему TypeScript-типу."
source: "https://zod.dev/api#matching-an-existing-type"
category: "api"
tags:
  - zod
  - api
  - typescript
  - types
---

## Соответствие существующему типу

Иногда первичен тип: модель базы данных, тип из сгенерированного клиента, интерфейс, который вам не принадлежит. Передайте его в `z.toZod<T>()`, и TypeScript проверит, что выходной тип схемы в точности равен `T`.

```ts
type Player = {
  username: string;
  xp: number;
};

const Player = z.toZod<Player>()(
  z.object({
    username: z.string(),
    xp: z.number(),
  })
);

Player.shape.username; // ZodString — the schema is returned unchanged
```

Проверка идёт на точное равенство типов, поэтому любое расхождение с типом является ошибкой компиляции:

```ts
z.toZod<Player>()(
  z.object({
    username: z.string(),
    xp: z.number(),
    admin: z.boolean(), // ❌ extra key
  })
);
```

Обычная альтернатива — `satisfies z.ZodType<Player>`, который проверяет только совместимость по присваиванию (assignability). Она отлавливает отсутствующий обязательный ключ, но лишние ключи, пропущенные необязательные ключи и просто `z.any()` проходят незамеченными:

```ts
z.object({
  username: z.string(),
  xp: z.number(),
  admin: z.boolean(),
}) satisfies z.ZodType<Player>; // ✅ no error

z.any() satisfies z.ZodType<Player>; // ✅ no error
```

Целевой enum соответствует `z.enum(...)` и остаётся номинальным (nominal) — обычное объединение литералов ему не удовлетворяет:

```ts
enum Level {
  Noob = "noob",
  Pro = "pro",
}

z.toZod<{ level: Level }>()(z.object({ level: z.enum(Level) })); // ✅
z.toZod<{ level: Level }>()(z.object({ level: z.enum(["noob", "pro"]) })); // ❌
```

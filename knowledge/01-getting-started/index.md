---
title: "Введение в Zod"
description: "Что такое Zod, его возможности, установка, требования и экосистема."
source: "https://zod.dev"
category: "getting-started"
tags:
  - zod
  - introduction
  - installation
---

> **Примечание.** Zod 4 стабилен. Прочитайте [примечания к выпуску](https://zod.dev/v4) и [руководство по миграции](https://zod.dev/v4/changelog).

## Введение

Zod — библиотека валидации, ориентированная в первую очередь на TypeScript. С помощью Zod вы можете определять *схемы* (schemas), которые используются для валидации данных — от простой строки `string` до сложного вложенного объекта.

```ts
import * as z from "zod";

const User = z.object({
  name: z.string(),
});

// some untrusted data...
const input = { /* stuff */ };

// the parsed result is validated and type safe!
const data = User.parse(input);

// so you can use it with confidence :)
console.log(data.name);
```

## Возможности

- Ноль внешних зависимостей
- Работает в Node.js и всех современных браузерах
- Крошечный размер: 2 КБ основного бандла (gzip)
- Неизменяемый API (immutable): методы возвращают новый экземпляр
- Лаконичный интерфейс
- Работает с TypeScript и обычным JS
- Встроенное преобразование в JSON Schema
- Обширная экосистема

## Установка

```sh
npm install zod
```

> Zod также доступен как `@zod/zod` на [jsr.io](https://jsr.io/@zod/zod).

Zod предоставляет MCP-сервер, который агенты могут использовать для поиска по документации Zod. Чтобы добавить его в ваш редактор, следуйте [этой инструкции](https://share.inkeep.com/zod/mcp). Кроме того, Zod предоставляет файл [llms.txt](https://zod.dev/llms.txt).

## Требования

Zod тестируется на *TypeScript v5.5* и более поздних версиях. Более старые версии могут работать, но официально не поддерживаются.

### `"strict"`

Необходимо включить режим `strict` в вашем `tsconfig.json`. Это лучшая практика для всех проектов на TypeScript.

```ts
// tsconfig.json
{
  // ...
  "compilerOptions": {
    // ...
    "strict": true
  }
}
```

## Экосистема

У Zod есть активно развивающаяся экосистема библиотек, инструментов и интеграций. Полный список библиотек, которые поддерживают Zod или построены на его основе, приведён на [странице экосистемы](https://zod.dev/ecosystem).

- [Ресурсы](https://zod.dev/ecosystem?id=resources)
- [Библиотеки API](https://zod.dev/ecosystem?id=api-libraries)
- [Интеграции с формами](https://zod.dev/ecosystem?id=form-integrations)
- [Zod to X](https://zod.dev/ecosystem?id=zod-to-x)
- [X to Zod](https://zod.dev/ecosystem?id=x-to-zod)
- [Библиотеки для моков](https://zod.dev/ecosystem?id=mocking-libraries)
- [Powered by Zod](https://zod.dev/ecosystem?id=powered-by-zod)

Я также участвую в следующих проектах и хотел бы их выделить:

- [tRPC](https://trpc.io) — сквозные типобезопасные API с поддержкой схем Zod
- [React Hook Form](https://react-hook-form.com) — валидация форм на основе хуков с [резолвером Zod](https://react-hook-form.com/docs/useform#resolver)
- [zshy](https://github.com/colinhacks/zshy) — изначально создан как внутренний инструмент сборки Zod. Инструмент сборки для библиотек на TypeScript без бандлера, со всем необходимым «из коробки». Работает на `tsc`.

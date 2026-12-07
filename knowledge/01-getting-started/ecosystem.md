---
title: "Экосистема"
description: "Обзор библиотек, инструментов и интеграций, поддерживающих Zod 4."
source: "https://zod.dev/ecosystem"
category: "getting-started"
tags:
  - zod
  - ecosystem
  - integrations
  - libraries
---

> **Примечание.** Раздел «Экосистема» посвящён библиотекам, которые поддерживают Zod 4. Если ваша библиотека поддерживает Zod 4, отправьте PR, чтобы добавить её. Для библиотек, работающих с Zod 3, обратитесь к [v3.zod.dev](https://v3.zod.dev/?id=ecosystem).

Число инструментов, созданных на основе Zod или поддерживающих его нативно, постоянно растёт! Если вы создали инструмент или библиотеку на основе Zod, сообщите об этом [в Twitter](https://x.com/colinhacks) или [начните обсуждение](https://github.com/colinhacks/zod/discussions). Я добавлю его ниже и напишу о нём в Twitter.

## Ресурсы

- [Учебник Total TypeScript по Zod](https://www.totaltypescript.com/tutorials/zod) от [@mattpocockuk](https://x.com/mattpocockuk)
- [Как закрыть слепое пятно TypeScript: проверка типов во время выполнения](https://www.youtube.com/watch?v=rY_XqfSHock) от [@jherr](https://x.com/jherr)
- [Валидация переменных окружения с помощью Zod](https://catalins.tech/validate-environment-variables-with-zod/) от [@catalinmpit](https://x.com/catalinmpit)

## API-библиотеки

| Название | Описание |
| --- | --- |
| [`tRPC`](https://github.com/trpc/trpc) | Создавайте типобезопасные API от клиента до сервера без GraphQL. |
| [`GQLoom`](https://gqloom.dev/) | Собирайте схему GraphQL и резолверы на основе Zod. |
| [`oRPC`](https://orpc.unnoq.com/) | Типобезопасные API — просто. |
| [`Express Zod API`](https://github.com/RobinTail/express-zod-api) | Создание API на Express с валидацией ввода-вывода и middleware, документацией OpenAPI и типобезопасным клиентом. |
| [`nestjs-zod`](https://github.com/BenLorantfy/nestjs-zod) | Интеграция NestJS и Zod. Создавайте DTO NestJS с помощью Zod, сериализуйте с помощью Zod и генерируйте документацию OpenAPI из схем Zod. |
| [`Zod Sockets`](https://github.com/RobinTail/zod-sockets) | Решение на Socket.IO с валидацией ввода-вывода, генератором AsyncAPI и типобезопасной картой событий. |
| [`Zod JSON-RPC`](https://github.com/danscan/zod-jsonrpc) | Типобезопасная клиент-серверная библиотека JSON-RPC 2.0 на основе Zod. |
| [`upfetch`](https://github.com/L-Blondy/up-fetch) | Расширенный конструктор fetch-клиентов. |
| [`zodql`](https://github.com/mattiasahlsen/zodql) | Единая схема Zod как источник истины для GraphQL-запроса, выводимого типа ответа и валидации во время выполнения. |

## Интеграции с формами

| Название | Описание |
| --- | --- |
| [`regle`](https://github.com/victorgarciaesgi/regle) | Headless-библиотека валидации форм для Vue.js. |
| [`conform`](https://conform.guide/api/zod/parseWithZod) | Типобезопасная библиотека валидации форм, использующая веб-основы для прогрессивного улучшения HTML-форм с полной поддержкой серверных фреймворков, таких как Remix и Next.js. |
| [`Superforms`](https://superforms.rocks) | Делает работу с формами в SvelteKit приятной! |
| [`zod-validation-error`](https://github.com/causaly/zod-validation-error) | Генерация понятных пользователю сообщений об ошибках из экземпляров ZodError. |
| [`zod-i18n-map`](https://github.com/aiji42/zod-i18n) | Перевод сообщений об ошибках Zod с помощью i18next, включая языки и имена полей для каждого запроса. |
| [`svelte-jsonschema-form`](https://x0k.dev/svelte-jsonschema-form/validators/zod4/) | Библиотека для Svelte 5 для создания форм на основе JSON-схемы. |
| [`frrm`](https://www.npmjs.com/package/frrm) | Крошечная 0,5 КБ абстракция HTML-форм на основе Zod, которая просто летает. |
| [`react-f3`](https://www.npmjs.com/package/react-f3) | Компоненты, хуки и утилиты для создания и управления приятно простыми формами в React. |
| [`Attaform`](https://attaform.dev) | Типобезопасная библиотека форм на основе Zod для Vue 3 и Nuxt. |
| [`zod-form-action`](https://github.com/Vish05/zod-form-action) | Крошечный помощник для подключения валидации Zod к React useActionState — типизированные ошибки полей без шаблонного кода. |

## Zod в X

| Название | Описание |
| --- | --- |
| [`zod-openapi`](https://github.com/samchungy/zod-openapi) | Создание документации OpenAPI v3.x с помощью схем Zod. |
| [`fastify-zod-openapi`](https://github.com/samchungy/fastify-zod-openapi) | Тип-провайдер, валидация, сериализация для Fastify и поддержка @fastify/swagger для схем Zod. |
| [`zod2md`](https://github.com/matejchalk/zod2md) | Генерация Markdown-документации из схем Zod. |
| [`prisma-zod-generator`](https://github.com/omar-dulaimi/prisma-zod-generator) | Генерация схем Zod из схемы Prisma с полной поддержкой методов ZodObject. |
| [`@traversable/zod`](https://github.com/traversable/schema/tree/main/packages/zod) | Создайте свою библиотеку «Zod to x» или выберите один из 25+ готовых трансформеров. |
| [`zod-mongo-schema`](https://github.com/udohjeremiah/zod-mongo-schema) | Без усилий конвертируйте схемы Zod в JSON-схемы, совместимые с MongoDB. |
| [`convex-helpers`](https://github.com/get-convex/convex-helpers/blob/main/packages/convex-helpers/README.md#zod-validation) | Используйте Zod для валидации аргументов и возвращаемых значений функций Convex, а также для создания схем базы данных Convex. |
| [`@nullix/zod-mongoose`](https://zodmongoose.com/) | Преобразуйте схемы zod в типобезопасные схемы mongoose с полностью прозрачными опциями и помощниками mongoose. |

## X в Zod

| Название | Описание |
| --- | --- |
| [`orval`](https://github.com/orval-labs/orval) | Генерация схем Zod из схем OpenAPI. |
| [`kubb`](https://github.com/kubb-labs/kubb) | Универсальный набор инструментов для работы с API. |
| [`Hey API`](https://heyapi.dev/openapi-ts/plugins/zod) | Генерация кода из OpenAPI в TypeScript. Готовые к продакшену SDK, схемы Zod, хуки TanStack Query и 20+ плагинов. Используется в Vercel, OpenCode и PayPal. |
| [`valype`](https://github.com/yuzheng14/valype) | Определения типов TypeScript в валидатор времени выполнения (включая zod). |
| [`Prisma Zod Generator`](https://github.com/omar-dulaimi/prisma-zod-generator) | Генерация схем Zod с вариантами input/result/pure, минимальными/полными/пользовательскими настройками, выборочным выводом/фильтрацией, выводом в один/несколько файлов, правилами @zod, ограничителями глубины связей. |
| [`DRZL`](https://github.com/use-drzl/drzl) | Набор инструментов для Drizzle ORM, который может генерировать валидаторы Zod из схем(ы), а также типизированные сервисы и строго типизированные роутеры (oRPC/tRPC/и т. д.). |
| [`convex-helpers`](https://github.com/get-convex/convex-helpers/blob/main/packages/convex-helpers/README.md#zod-validation) | Генерация схем Zod из валидаторов Convex. |
| [`Hono Takibi`](https://github.com/nakita628/hono-takibi) | Hono Takibi — генератор кода из OpenAPI в @hono/zod-openapi. |
| [`tauri-typegen`](https://github.com/thwbh/tauri-typegen) | tauri-typegen позволяет генерировать схемы Zod и хуки валидации для кроссплатформенного фреймворка приложений @tauri-apps/tauri на Rust. |
| [`@apical-ts/craft`](https://gunzip.github.io/apical-ts/) | Генератор из OpenAPI в TypeScript для создания типобезопасных клиентов и серверов с Zod. |

## Библиотеки для мокирования

| Название | Описание |
| --- | --- |
| [`zod-schema-faker`](https://github.com/soc221b/zod-schema-faker) | Генерация фиктивных данных из схем zod. Работает на @faker-js/faker и randexp.js. |
| [`zocker`](https://zocker.sigrist.dev) | Генерирует валидные, семантически осмысленные данные для ваших схем Zod. |
| [`@traversable/zod-test`](https://github.com/traversable/schema/tree/main/packages/zod-test) | Генератор случайных схем zod, созданный для фаззинга; включает генераторы как валидных, так и невалидных данных. |
| [`Mimlet`](https://jeffreynijs.github.io/mimlet/) | Типизированные конструкторы фикстур для Zod 4 с генерацией входных данных на основе схемы и нативной валидацией. |

## Работает на Zod

| Название | Описание |
| --- | --- |
| [`zod-config`](https://github.com/alexmarqs/zod-config) | Загружайте конфигурации из разных источников с гибкими адаптерами, обеспечивая типобезопасность с помощью Zod. |
| [`Composable Functions`](https://github.com/seasonedcc/composable-functions) | Типы и функции, которые делают композицию простой и безопасной. |
| [`zod-xlsx`](https://github.com/sidwebworks/zod-xlsx) | Валидатор ресурсов на основе xlsx с использованием схем Zod для импорта данных и не только. |
| [`bupkis`](https://github.com/boneskull/bupkis) | Необычайно расширяемые утверждения для прекрасных людей. |
| [`Fn Sphere`](https://github.com/lawvs/fn-sphere) | Инструментарий на основе Zod для создания мощных типобезопасных фильтров в веб-приложениях. |
| [`zodgres`](https://github.com/endel/zodgres) | Postgres.js + Zod: коллекции базы данных со статическим выводом типов и автоматическими миграциями. |
| [`validex`](https://github.com/chiptoma/validex) | 25 tree-shakeable правил валидации для распространённых полей (email, телефон, пароль и т. д.) со структурированными кодами ошибок, i18n и адаптерами для фреймворков. |
| [`json-up`](https://github.com/Nano-Collective/json-up) | Быстрый типобезопасный инструмент миграции JSON с валидацией по схемам Zod. |
| [`@chrock-studio/overload`](https://jsr.io/@chrock-studio/overload) | Лёгкая типобезопасная библиотека перегрузки функций времени выполнения, позволяющая диспетчеризацию по типам аргументов. |
| [`ArkEnv`](https://github.com/yamcodes/arkenv) | Валидация переменных окружения от редактора до времени выполнения для Next.js, Nuxt, Node.js, Vite, Bun и не только. |
| [`fullproduct.dev`](https://fullproduct.dev) | Подход на основе Zod и TypeScript для создания универсальных приложений Expo + Next.js, где схемы служат единым источником истины. |
| [`MongoZod`](https://mongozod.dev) | MongoDB, где схема Zod — единый источник истины: она валидирует каждую запись, типизирует каждый запрос и определяет, что принимает каждый эндпоинт. |

## Утилиты Zod

| Название | Описание |
| --- | --- |
| [`zod-compiler`](https://github.com/gajus/zod-compiler) | Компилирует схемы Zod в функции валидации без накладных расходов во время сборки. Работает с Vite, webpack, esbuild, Rollup и др. |
| [`babel-plugin-zod-hoist`](https://github.com/gajus/babel-plugin-zod-hoist) | Плагин Babel, оптимизирующий производительность Zod путём поднятия определений схем в начало файла, избегая повторных затрат на инициализацию. |
| [`eslint-plugin-import-zod`](https://github.com/samchungy/eslint-plugin-import-zod) | Плагин ESLint для принудительного использования импорта по пространству имён для Zod. |
| [`zod-playground`](https://github.com/marilari88/zod-playground) | Интерактивная песочница для тестирования и изучения схем Zod и Zod mini в реальном времени. |
| [`eslint-zod`](https://github.com/marcalexiei/eslint-zod) | Плагины ESLint, добавляющие пользовательские правила линтинга для соблюдения лучших практик при работе с Zod и/или Zod Mini. |
| [`Zod Compare`](https://github.com/lawvs/zod-compare) | Утилита для рекурсивного сравнения схем Zod. |
| [`zod-ir`](https://github.com/Reza-kh80/zod-ir) | Всесторонняя валидация иранских структур данных (национальный код, банковские карты, Sheba, криптовалюта и т. д.) с умным извлечением метаданных (названия банков, логотипы). Без зависимостей. |
| [`Zod AOT`](https://github.com/wakita181009/zod-aot) | Компилирует схемы Zod в функции валидации без накладных расходов во время сборки. Валидация в 2–64 раза быстрее без изменений кода. |
| [`@chrock-studio/zod-utils`](https://jsr.io/@chrock-studio/zod-utils) | Набор утилит Zod, ориентированных на расширенный функционал (например, Rich Domain Models без классов при сохранении чистых структур данных). |
| [`oxlint-plugin-import-zod`](https://github.com/samchungy/oxlint-plugin-import-zod) | Плагин Oxlint для принудительного использования импорта по пространству имён для Zod. |
| [`shorn`](https://shorn.dev) | Компактная бинарная сериализация, использующая вашу схему Zod как формат передачи данных. Без IDL и генерации кода. |
| [`zod-india`](https://github.com/Krrishkumar125/zod-india) | Схемы Zod для индийских идентификаторов (GSTIN, PAN, IFSC, UPI, Aadhaar, PIN) с проверкой контрольных сумм GSTIN и Aadhaar. |

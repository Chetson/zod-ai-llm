---
title: "Как устроен класс схемы Zod"
description: "Разбор внутреннего устройства классов схем Zod на основе композируемых typesafe-трейтов."
source: "https://zod.dev/blog/how-a-zod-schema-class-is-built"
category: "blog"
tags:
  - zod
  - blog
  - internals
  - classes
---

И Zod, и Zod Mini — это пользовательские «API-фронтенды» над общим набором внутренних валидаторов Zod Core (`"zod/core"`).

Zod — флюентный (method-first) и оптимизирован для читаемости и обнаруживаемости, тогда как Zod Mini функциональный и оптимизирован для tree-shaking и размера бандла.

Отсюда возникают непростые проблемы. Структура классов Zod не является чисто иерархической. Обычная строковая схема Zod должна функционально наследовать и класс `$ZodString` из Zod Core, который реализует всю валидацию строк, и класс `ZodType`, определяющий базовые методы Zod вроде `.optional()`, `.nullable()` и т. д. Это классическая проблема «ромбовидного наследования» (diamond inheritance).

![Ромбовидное наследование: $ZodType на вершине, разделяется на $ZodString (Zod Core, валидация строк) и ZodType (классический, .optional() / .nullable()), которые встречаются в ZodString.](https://zod.dev/blog/diamond-light.png)

*Ромбовидное наследование ZodString*

Поскольку JavaScript не поддерживает множественное наследование, Zod реализует *паттерн typesafe-трейтов*. Каждый «трейт» — это интерфейс в паре с функцией-инициализатором.

```ts
import { $constructor } from "zod/v4/core";

interface Pet {
  _zod: { def: { name: string } };
  name: string;
  greet(): string;
}

const Pet: $constructor<Pet> = $constructor("Pet", (inst, def) => {
  inst.name = def.name;
  inst.greet = () => `${inst.name} says hi`;
});
```

Если пока это звучит в точности как обычный класс, вы правы. Экземпляр можно создать через `new Pet({...})`, как обычно.

```ts
new Pet({ name: "Rex" }).greet(); // "Rex says hi"
```

Кроме того, можно задним числом наделить существующий объект функциональностью трейта с помощью статического метода `.init()`. Это как конструктор, только его можно «применить» к уже существующим объектам.

```ts
const obj = {};

Pet.init(obj, { name: "Rex" });
obj.greet(); // => "Rex says hi"
```

Это открывает паттерны в духе множественного наследования. Вместо того чтобы ограничиваться одним вызовом `super()` в конструкторе класса, можно определять трейты, которые сами компонуют несколько других трейтов.

Посмотрим на пример. Ниже мы определяем простые трейты `Swimmer` и `Flyer`.

```ts
interface Swimmer extends Pet {
  swim(): string;
}
const Swimmer: $constructor<Swimmer> = $constructor("Swimmer", (inst, def) => {
  Pet.init(inst, def);
  inst.swim = () => `${inst.name} swims`;
});

interface Flyer extends Pet {
  fly(): string;
}
const Flyer: $constructor<Flyer> = $constructor("Flyer", (inst, def) => {
  Pet.init(inst, def);
  inst.fly = () => `${inst.name} flies`;
});
```

Теперь можно определить `Duck` — новый класс, который наследует оба (на самом деле это «составной трейт»):

```ts
interface Duck extends Swimmer, Flyer {}

const Duck: $constructor<Duck> = $constructor("Duck", (inst, def) => {
  Swimmer.init(inst, def);
  Flyer.init(inst, def);
});
```

Это позволяет создавать экземпляры через конструктор Duck как обычно, но полученные экземпляры наследуют рантайм-функциональность нескольких родительских классов (типобезопасным образом).

```ts
const duck = new Duck({ name: "Rex" });
duck.greet(); // "Rex says hi"
duck.swim(); // "Rex swims"
duck.fly(); // "Rex flies"

duck._zod.traits; // a Set of implemented traits
// => Set(['Duck', 'Swimmer', 'Pet', 'Flyer'])
```

Это тот же паттерн ромбовидного наследования, который использует Zod.

```
                  Pet
               /       \
        Swimmer         Flyer
               \       /
                  Duck
```

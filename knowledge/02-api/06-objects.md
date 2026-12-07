---
title: "Объекты и рекурсивные объекты"
description: "Схемы объектов, модификаторы форм, рекурсивные схемы и обработка ошибок циклических ссылок."
source: "https://zod.dev/api#objects"
category: "api"
tags:
  - zod
  - api
  - objects
  - recursive
---

## Объекты

Чтобы определить тип объекта:

```ts z.object
  // all properties are required by default
  const Person = z.object({
    name: z.string(),
    age: z.number(),
  });

  type Person = z.infer<typeof Person>;
  // => { name: string; age: number; }
  ```
По умолчанию все свойства обязательны. Чтобы сделать некоторые свойства необязательными:

**Zod**

```ts z.object
const Dog = z.object({
  name: z.string(),
  age: z.number().optional(),
});

Dog.parse({ name: "Yeller" }); // ✅
```

**Zod Mini**

```ts z.object
const Dog = z.object({
  name: z.string(),
  age: z.optional(z.number())
});

Dog.parse({ name: "Yeller" }); // ✅
```

По умолчанию нераспознанные ключи *отбрасываются* (stripped) из результата разбора:

```ts z.object
Dog.parse({ name: "Yeller", extraKey: true });
// => { name: "Yeller" }
```

### `z.strictObject`

Чтобы определить *строгую* (strict) схему, которая выбрасывает ошибку при обнаружении неизвестных ключей:

```ts z.object
const StrictDog = z.strictObject({
  name: z.string(),
});

StrictDog.parse({ name: "Yeller", extraKey: true });
// ❌ throws
```

### `z.looseObject`

Чтобы определить *нестрогую* (loose) схему, которая позволяет неизвестным ключам проходить через разбор:

```ts z.object
const LooseDog = z.looseObject({
  name: z.string(),
});

LooseDog.parse({ name: "Yeller", extraKey: true });
// => { name: "Yeller", extraKey: true }
```

### `.catchall()`

Чтобы определить *схему catchall*, которая будет использоваться для валидации любых нераспознанных ключей:

**Zod**

```ts z.object
const DogWithStrings = z
  .object({
    name: z.string(),
    age: z.number().optional(),
  })
  .catchall(z.string());


DogWithStrings.parse({ name: "Yeller", extraKey: "extraValue" }); // ✅
DogWithStrings.parse({ name: "Yeller", extraKey: 42 }); // ❌
```

**Zod Mini**

```ts z.object
const DogWithStrings = z.catchall(
  z.object({
    name: z.string(),
    age: z.optional(z.number()),
  }),
  z.string()
);

DogWithStrings.parse({ name: "Yeller", extraKey: "extraValue" }); // ✅
DogWithStrings.parse({ name: "Yeller", extraKey: 42 }); // ❌
```

### `.shape`

Чтобы получить доступ к внутренним схемам:

**Zod**

```ts
Dog.shape.name; // => string schema
Dog.shape.age; // => number schema
```

**Zod Mini**

```ts
Dog.def.shape.name; // => string schema
Dog.def.shape.age; // => number schema
```

### `.keyof()`

Чтобы создать схему `ZodEnum` из ключей схемы объекта:

**Zod**

```ts
const keySchema = Dog.keyof();
// => ZodEnum<{ name: "name"; age: "age" }>
```

**Zod Mini**

```ts
const keySchema = z.keyof(Dog);
// => ZodEnum<{ name: "name"; age: "age" }>
```

### `.extend()`

Чтобы добавить дополнительные поля к схеме объекта:

**Zod**

```ts
const DogWithBreed = Dog.extend({
  breed: z.string(),
});
```

**Zod Mini**

```ts
const DogWithBreed = z.extend(Dog, {
  breed: z.string(),
});
```

Этот API можно использовать для перезаписи существующих полей! Будьте осторожны с такой возможностью! Если две схемы содержат одинаковые ключи, B перезапишет A.

> **Примечание.** **Альтернатива: синтаксис расширения (spread syntax)** — можно также вовсе обойтись без `.extend()`, создав полностью новую схему объекта. Это делает уровень строгости итоговой схемы визуально очевидным.
>
> ```ts
> const DogWithBreed = z.object({ // or z.strictObject() or z.looseObject()...
>   ...Dog.shape,
>   breed: z.string(),
> });
> ```
>
> Так же можно объединить несколько объектов за один раз.
>
> ```ts
> const DogWithBreed = z.object({
>   ...Animal.shape,
>   ...Pet.shape,
>   breed: z.string(),
> });
> ```
>
> У этого подхода есть несколько преимуществ:
>
> 1. Он использует возможности самого языка ([spread syntax](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Operators/Spread_syntax)), а не API, специфичные для библиотеки.
> 2. Тот же синтаксис работает и в Zod, и в Zod Mini.
> 3. Он более эффективен для `tsc` — метод `.extend()` может быть затратным на больших схемах, а из-за [ограничения TypeScript](https://github.com/microsoft/TypeScript/pull/61505) затраты растут квадратично при цепочечных вызовах.
> 4. При желании вы можете изменить уровень строгости итоговой схемы, используя `z.strictObject()` или `z.looseObject()`.

### `.safeExtend()`

Метод `.safeExtend()` работает аналогично `.extend()`, но не позволяет перезаписать существующее свойство несовместимой по присваиванию схемой. Иными словами, результат `.safeExtend()` будет иметь выведенный тип, который [`extends`](https://www.typescriptlang.org/docs/handbook/2/conditional-types.html#conditional-type-constraints) исходный (в смысле TypeScript).

```ts
z.object({ a: z.string() }).safeExtend({ a: z.string().min(5) }); // ✅
z.object({ a: z.string() }).safeExtend({ a: z.any() }); // ✅
z.object({ a: z.string() }).safeExtend({ a: z.number() });
//                                       ^  ❌ ZodNumber is not assignable 
```

Используйте `.safeExtend()` для расширения схем, содержащих уточнения (refinements). (Обычный `.extend()` выбросит ошибку при использовании на схемах с уточнениями.)

**Zod**

```ts
const Base = z.object({
  a: z.string(),
  b: z.string()
}).refine(user => user.a === user.b);

// Extended inherits the refinements of Base
const Extended = Base.safeExtend({
  a: z.string().min(10)
});
```

**Zod Mini**

```ts
const Base = z.object({
  a: z.string(),
  b: z.string()
}).check(z.refine(user => user.a === user.b));

// Extended inherits the refinements of Base
const Extended = z.safeExtend(Base, {
  a: z.string().check(z.minLength(10))
});
```

### `.pick()`

Вдохновлённые встроенными в TypeScript служебными типами `Pick` и `Omit`, Zod предоставляет отдельные API для выбора и исключения определённых ключей из схемы объекта.

Исходя из этой исходной схемы:

```ts z.object
const Recipe = z.object({
  title: z.string(),
  description: z.string().optional(),
  ingredients: z.array(z.string()),
});
// { title: string; description?: string | undefined; ingredients: string[] }
```
Чтобы выбрать определённые ключи:

**Zod**

```ts zod
const JustTheTitle = Recipe.pick({ title: true });
```

**Zod Mini**

```ts
const JustTheTitle = z.pick(Recipe, { title: true });
```

### `.omit()`

Чтобы исключить определённые ключи:

**Zod**

```ts zod
const RecipeNoId = Recipe.omit({ id: true });
```

**Zod Mini**

```ts
const RecipeNoId = z.omit(Recipe, { id: true });
```

### `.partial()`

Для удобства Zod предоставляет отдельный API, позволяющий сделать некоторые или все свойства необязательными, вдохновлённый встроенным служебным типом TypeScript [`Partial`](https://www.typescriptlang.org/docs/handbook/utility-types.html#partialtype).

Чтобы сделать все поля необязательными:

**Zod**

```ts zod
const PartialRecipe = Recipe.partial();
// { title?: string | undefined; description?: string | undefined; ingredients?: string[] | undefined }
```

**Zod Mini**

```ts
const PartialRecipe = z.partial(Recipe);
// { title?: string | undefined; description?: string | undefined; ingredients?: string[] | undefined }
```

Чтобы сделать необязательными определённые свойства:

**Zod**

```ts zod
const RecipeOptionalIngredients = Recipe.partial({
  ingredients: true,
});
// { title: string; description?: string | undefined; ingredients?: string[] | undefined }
```

**Zod Mini**

```ts
const RecipeOptionalIngredients = z.partial(Recipe, {
  ingredients: true,
});
// { title: string; description?: string | undefined; ingredients?: string[] | undefined }
```

### `.exactPartial()`

Идентичен `.partial()`, но оборачивает каждое поле в [`exactOptional()`](#optionals) вместо `optional()`:

**Zod**

```ts zod
const PartialRecipe = Recipe.exactPartial();
// { title?: string; description?: string | undefined; ingredients?: string[] }
```

**Zod Mini**

```ts
const PartialRecipe = z.exactPartial(Recipe);
// { title?: string; description?: string | undefined; ingredients?: string[] }
```

### `z.deepPartial()` [#deep-partial]

Там, где `.partial()` затрагивает только форму верхнего уровня, `z.deepPartial()` рекурсивно проходит по каждому объекту в дереве — через массивы, кортежи, объединения, записи и обёртки.

```ts
const Post = z.object({
  title: z.string(),
  author: z.object({ name: z.string(), email: z.string() }),
});

z.deepPartial(Post).parse({ author: {} }); // ✅
```

Исходная схема никогда не изменяется, и результат по-прежнему остаётся `ZodObject`, поэтому `.shape` и `.extend()` продолжают работать. [Размеченное объединение](#discriminated-unions) вырождается в обычный `z.union()`, поскольку необязательный дискриминатор нарушает размеченный поиск. Как и `.partial()`, метод выбрасывает ошибку на объекте, несущем собственное [уточнение](#refinements).

### `.required()`

Zod предоставляет API для того, чтобы сделать некоторые или все свойства *обязательными*, вдохновлённый служебным типом TypeScript [`Required`](https://www.typescriptlang.org/docs/handbook/utility-types.html#requiredtype).

Чтобы сделать все свойства обязательными:

**Zod**

```ts zod
const RequiredRecipe = Recipe.required();
// { title: string; description: string; ingredients: string[] }
```

**Zod Mini**

```ts
const RequiredRecipe = z.required(Recipe);
// { title: string; description: string; ingredients: string[] }
```

Чтобы сделать обязательными определённые свойства:

**Zod**

```ts zod
const RecipeRequiredDescription = Recipe.required({description: true});
// { title: string; description: string; ingredients: string[] }
```

**Zod Mini**

```ts
const RecipeRequiredDescription = z.required(Recipe, {description: true});
// { title: string; description: string; ingredients: string[] }
```

### Символьные ключи

Форма (shape) может объявлять символьный ключ (symbol key). Символ, объявленный через `const`, выводится как `unique symbol`, поэтому ключ отслеживается в выведенном типе, а его значение валидируется как любое другое:

```ts
const TAG = Symbol("tag");
const Post = z.object({ title: z.string(), [TAG]: z.number() });
// { title: string; [TAG]: number }

Post.parse({ title: "hello", [TAG]: 42 }); // ✅
Post.parse({ title: "hello" });            // ❌ the symbol key is required
```

Объявленные символьные ключи работают с `.partial()`, `.pick()`, `.omit()`, `.extend()` и остальными методами. Символьные ключи, которые форма не объявляет, игнорируются — `z.looseObject()` не пропустит их, а `z.strictObject()` не отметит их как ошибку.

## Рекурсивные объекты

Чтобы определить самоссылающийся тип, используйте [геттер](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Functions/get) на ключе. Это позволяет JavaScript разрешить циклическую схему во время выполнения.

```ts
const Category = z.object({
  name: z.string(),
  get subcategories(){
    return z.array(Category)
  }
});

type Category = z.infer<typeof Category>;
// { name: string; subcategories: Category[] }
```

Циклические входные данные работают в Zod из коробки. Из соображений размера бандла Zod Mini требует явной регистрации мемоизатора (memoizer) — см. пример кода.

**Zod**

```ts
const input: any = { name: "root", subcategories: [] };
input.subcategories.push(input);

const result = Category.parse(input);
result.subcategories[0] === result; // true

// the output graph mirrors the input graph
result.subcategories[0].subcategories[0] === result; // true
```

**Zod Mini**

```ts
// Zod Mini requires a memoizer, registered before schemas are defined
z.config({ memoizer: z.memoizer() });

const input: any = { name: "root", subcategories: [] };
input.subcategories.push(input);

const result = Category.parse(input);
result.subcategories[0] === result; // true
```

Регистрируйте мемоизатор в Zod Mini также для рекурсивного `z.union()` — либо используйте `z.discriminatedUnion()`.

Вы также можете описать *взаимно рекурсивные типы*:

```ts
const User = z.object({
  email: z.email(),
  get posts(){
    return z.array(Post)
  }
});

const Post = z.object({
  title: z.string(),
  get author(){
    return User
  }
});
```

Все API объектов (`.pick()`, `.omit()`, `.required()`, `.partial()` и т. д.) работают так, как и ожидается.

### Ошибки циклических ссылок

Из-за ограничений TypeScript вывод рекурсивных типов бывает капризным и работает лишь в некоторых сценариях. Некоторые более сложные типы могут вызывать ошибки рекурсивного типа, подобные этой:

```ts
const Activity = z.object({
  name: z.string(),
  get subactivities() {
    // ^ ❌ 'subactivities' implicitly has return type 'any' because it does not
    // have a return type annotation and is referenced directly or indirectly
    // in one of its return expressions.ts(7023)

    return z.nullable(z.array(Activity));
  },
});
```

В таких случаях ошибку можно устранить с помощью аннотации типа на проблемном геттере:

```ts
const Activity = z.object({
  name: z.string(),
  get subactivities(): z.ZodNullable<z.ZodArray<typeof Activity>> {
    return z.nullable(z.array(Activity));
  },
});
```

---
title: "Zod 4.6: исправления и коммиты"
description: "Список исправлений ошибок и ссылки на коммиты релиза Zod 4.6."
source: "https://zod.dev/blog/zod-4-6"
category: "blog"
tags:
  - zod
  - blog
  - zod-4-6
  - bugfixes
---

## Исправления ошибок

### ⚠️ Карты ошибок выполняются при первом чтении `error`

Поскольку `safeParse()` теперь строит свою ошибку лениво, карты ошибок (error maps) — глобальные, локальные (locale) и заданные через `error` у отдельной схемы — выполняются при первом чтении `result.error`, а не во время разбора. Код, который переключает `z.config()` между разбором и чтением, получит более новую конфигурацию. ([#6519](https://github.com/colinhacks/zod/pull/6519))

```ts
const result = schema.safeParse(12);
z.config(z.locales.fr());
result.error.issues[0].message; // French in 4.6, English in 4.5
```

Карта ошибок с побочным эффектом никогда не выполнится, если ошибку никто не прочитает. Разборы, выбрасывающие исключение, это не затрагивает: `.parse()` строит и выбрасывает свою ошибку сразу, никогда не идёт по ленивому пути, а его стек по-прежнему указывает на место вашего вызова.

### ⚠️ `z.emoji()` отвергает строки только из компонентов

Свойство Unicode `Emoji_Component` охватывает части, которые присоединяются к эмодзи, поэтому `z.emoji()` принимал `"123"`, `"#"`, `"*"`, а также одиночный нулевой соединитель (zero-width joiner), селектор вариации или модификатор тона кожи. Теперь шаблон требует как минимум один пиктограф, региональный индикатор или keycap. ([#6532](https://github.com/colinhacks/zod/pull/6532))

```ts
z.emoji().parse("😀");   // ✅
z.emoji().parse("1️⃣");   // ✅ the keycap is the anchor
z.emoji().parse("123");  // ❌ was accepted in 4.5
```

Флаги, флаги с подразделениями, эмодзи с модификатором тона кожи и последовательности ZWJ не изменились. Закрывает [#6515](https://github.com/colinhacks/zod/issues/6515).

### ⚠️ Параметры (options) числового перечисления больше не включают обратные отображения

Числовое перечисление (enum) в TypeScript во время выполнения также несёт своё обратное отображение (`0` в `"UK"`). Парсер уже игнорировал эти ключи, но `.options` читалось напрямую из объекта перечисления, поэтому перечисление из трёх членов перечисляло шесть значений, и три из них не проходили разбор. ([#6542](https://github.com/colinhacks/zod/pull/6542))

```ts
enum Country { UK, Germany, France }

z.enum(Country).options; // 4.5: ["UK", "Germany", "France", 0, 1, 2] — 4.6: [0, 1, 2]
```

### ⚠️ Шаблоны base64

Шаблоны времени выполнения для `z.base64()` и `z.base64url()` — это наборы символов, а длина и дополнение (padding) проверяются в коде, поэтому строка в несколько мегабайт больше не может переполнить стек регулярного выражения через составную схему. Вывод JSON Schema по-прежнему порождает точные блочные формы, поэтому `z.toJSONSchema()` не изменился. ([#6534](https://github.com/colinhacks/zod/pull/6534), [#6527](https://github.com/colinhacks/zod/pull/6527))

Встраивание `z.base64()` в шаблонный литерал теперь проверяет алфавит, но не длину — именно так там уже ведёт себя `z.creditCard()`. Экспортируемый `z.regexes.base64url` теперь имеет форму, учитывающую длину, поэтому переполняется на вводе в несколько мегабайт так же, как `z.regexes.base64`.

### ⚠️ Шаблон email лишился опережающих проверок

`z.email()` начинался с двух опережающих проверок (lookaheads), и вторая просматривала всю строку до начала сопоставления. Обе удалены, а правило, которое они обеспечивали — отсутствие пустого сегмента в локальной части, — выражено структурно, поэтому `z.email()` принимает и отвергает ровно то же, что и раньше. Валидные адреса валидируются примерно вдвое быстрее. ([#6573](https://github.com/colinhacks/zod/pull/6573))

Строка шаблона видна пользователю, и каждая её копия меняется: `z.regexes.email`, в котором теперь нет захватывающих групп — ни одна из двух, которые он раньше предоставлял, не содержала пригодного значения; `issue.pattern` при неудачном `z.email()`; и `pattern`, который порождает `z.toJSONSchema()`, — он больше не содержит опережающей проверки, поэтому его могут скомпилировать валидаторы вне ECMAScript.

Встраивание email в шаблонный литерал также перестаёт применять его правило о запрете подряд идущих точек к остальной строке.

```ts
z.templateLiteral([z.email(), "|", z.string()]).parse("a@b.cc|a..b");
// 4.5: ❌ — the lookahead reached past the email segment — 4.6: ✅
```

### ⚠️ Цепочки проверок больше не перезаписывают друг друга в JSON Schema

Раньше каждая проверка записывала свои границы в схему по мере присоединения, в порядке цепочки, поэтому проверка формата, применённая после `.min()` и `.max()`, заменяла более строгие значения своим диапазоном. Теперь конвертер сводит проверки как конъюнкцию. Порядок, в котором они объединены в цепочку, больше не влияет на вывод. ([#6554](https://github.com/colinhacks/zod/pull/6554), [#6553](https://github.com/colinhacks/zod/pull/6553))

```ts
z.toJSONSchema(z.number().min(0).max(23).int());
// 4.5: { minimum: -9007199254740991, maximum: 9007199254740991 }
// 4.6: { minimum: 0, maximum: 23 }
```

Разбор во время выполнения проверял границы во всех версиях. Неверной была только порождаемая схема. То же сведение исправляет ещё два случая: повторный `multipleOf` сохранял первый делитель и отбрасывал остальные, поэтому `z.number().multipleOf(2).multipleOf(3)` порождал схему, принимающую 4, а `z.string().min(8).length(5)` порождал `minLength: 5`, расширяя границу, которую среда выполнения по-прежнему отвергала. Закрывает [#6550](https://github.com/colinhacks/zod/issues/6550).

### ⚠️ Элементы метаданных материализуются при первом чтении

Восемь элементов схемы Zod Classic — `.format`, `.minLength`, `.maxLength`, `.minValue`, `.maxValue`, `.isInt`, `.minDate` и `.maxDate` — теперь вычисляются из проверок, а не записываются в каждый экземпляр при конструировании. Каждый из них — это геттер прототипа, который становится собственным свойством при первом чтении. ([#6554](https://github.com/colinhacks/zod/pull/6554))

```ts
const s = z.string().min(3).max(9);

Object.keys(s); // 4.5: ["def", "type", "format", "minLength", "maxLength"] — 4.6: ["def", "type"]
s.minLength;    // 3 in both
Object.keys(s); // 4.6: ["def", "type", "minLength"]
```

Ключ отсутствует, пока что-то его не прочитает, и `Object.assign({}, schema)` копирует только те элементы, которые были прочитаны. Удаление элемента восстанавливает геттер, и следующее чтение пересчитывает его.

Значения тоже могут меняться, поскольку геттеры читают то же сведение, что и конвертер JSON Schema. Цепочка, зависящая от порядка, теперь сообщает более строгую границу, а не ту, которую записала последняя проверка.

```ts
z.string().min(8).length(5).minLength; // 4.5: 5 — 4.6: 8
```

## Коммиты

Zod 4.6 включает 72 коммита.

- [`661673ae`](https://github.com/colinhacks/zod/commit/661673ae) docs: сделать логотип 9thCO видимым в светлой теме — [@colinhacks](https://github.com/colinhacks)
- [`6de10dce`](https://github.com/colinhacks/zod/commit/6de10dce) docs: привести списки спонсоров в соответствие со всеми активными спонсорствами ([#6579](https://github.com/colinhacks/zod/pull/6579)) — [@colinhacks](https://github.com/colinhacks)
- [`213ee75d`](https://github.com/colinhacks/zod/commit/213ee75d) feat(compile): добавить `z.withParser` для парсеров, сгенерированных извне ([#6575](https://github.com/colinhacks/zod/pull/6575)) — [@colinhacks](https://github.com/colinhacks)
- [`f9465d4e`](https://github.com/colinhacks/zod/commit/f9465d4e) docs: привести списки спонсоров в соответствие с активными спонсорствами ([#6576](https://github.com/colinhacks/zod/pull/6576)) — [@colinhacks](https://github.com/colinhacks)
- [`f7fd5548`](https://github.com/colinhacks/zod/commit/f7fd5548) perf(v4): убрать опережающие проверки из регулярного выражения email ([#6573](https://github.com/colinhacks/zod/pull/6573)) — [@colinhacks](https://github.com/colinhacks)
- [`36f17960`](https://github.com/colinhacks/zod/commit/36f17960) fix(v4): не давать мемоизатору удерживать завершённый разбор ([#6572](https://github.com/colinhacks/zod/pull/6572)) — [@colinhacks](https://github.com/colinhacks)
- [`22bed613`](https://github.com/colinhacks/zod/commit/22bed613) feat(v4): добавить строковый формат `z.iban()` с контрольной суммой mod-97 ([#6571](https://github.com/colinhacks/zod/pull/6571)) — [@colinhacks](https://github.com/colinhacks)
- [`c5b9bcb3`](https://github.com/colinhacks/zod/commit/c5b9bcb3) bench: измерить, во что обошёлся сгенерированному исходнику утёкший отступ рантайм-островка — [@colinhacks](https://github.com/colinhacks)
- [`e54716cb`](https://github.com/colinhacks/zod/commit/e54716cb) docs(ecosystem): добавить `@apical-ts/craft` ([#5946](https://github.com/colinhacks/zod/pull/5946)) — [@gunzip](https://github.com/gunzip)
- [`dcbcf052`](https://github.com/colinhacks/zod/commit/dcbcf052) fix(compile): откатывать отступ документа, когда дочерний генератор выбрасывает исключение ([#6570](https://github.com/colinhacks/zod/pull/6570)) — [@colinhacks](https://github.com/colinhacks)
- [`277613a6`](https://github.com/colinhacks/zod/commit/277613a6) docs: перенести процедуру релиза в локальные заметки мейнтейнера — [@colinhacks](https://github.com/colinhacks)
- [`eb1c1089`](https://github.com/colinhacks/zod/commit/eb1c1089) ci: выпускать релиз только по `workflow_dispatch` за окружением npm ([#6569](https://github.com/colinhacks/zod/pull/6569)) — [@colinhacks](https://github.com/colinhacks)
- [`741981ff`](https://github.com/colinhacks/zod/commit/741981ff) perf(compile): обход record через for-in, более дешёвое финализирование issue и генеративный дифференциал компиляции ([#6567](https://github.com/colinhacks/zod/pull/6567)) — [@colinhacks](https://github.com/colinhacks)
- [`804e0f52`](https://github.com/colinhacks/zod/commit/804e0f52) perf: запечатать экспорты CommonJS, чтобы `require("zod")` перестал читать через геттер ([#6564](https://github.com/colinhacks/zod/pull/6564)) — [@colinhacks](https://github.com/colinhacks)
- [`6f048367`](https://github.com/colinhacks/zod/commit/6f048367) fix(v4): выводить ограничения JSON Schema, сводя проверки в конвертере ([#6554](https://github.com/colinhacks/zod/pull/6554)) — [@colinhacks](https://github.com/colinhacks)
- [`e4d67f3e`](https://github.com/colinhacks/zod/commit/e4d67f3e) Перевести разработку и CI на Nub ([#6562](https://github.com/colinhacks/zod/pull/6562)) — [@colinhacks](https://github.com/colinhacks)
- [`7a002366`](https://github.com/colinhacks/zod/commit/7a002366) fix(v4): не позволять проверкам формата перезаписывать более строгие границы min/max ([#6553](https://github.com/colinhacks/zod/pull/6553)) — [@colinhacks](https://github.com/colinhacks)
- [`5489a532`](https://github.com/colinhacks/zod/commit/5489a532) test(v4): закрепить случай цепочки проверок, сохраняющий definite-защиту скомпилированного validate ([#6551](https://github.com/colinhacks/zod/pull/6551)) — [@colinhacks](https://github.com/colinhacks)
- [`e7604717`](https://github.com/colinhacks/zod/commit/e7604717) docs: отнести стоимость неудачи компиляции на запасной путь, а не на двойной проход — [@colinhacks](https://github.com/colinhacks)
- [`764ac59f`](https://github.com/colinhacks/zod/commit/764ac59f) perf(v4): завершать `z.validate` на первой ошибке в порядке разбора ([#6544](https://github.com/colinhacks/zod/pull/6544)) — [@colinhacks](https://github.com/colinhacks)
- [`07917f4c`](https://github.com/colinhacks/zod/commit/07917f4c) test(v4): закрепить поведение стека ленивой ошибки safeParse ([#6548](https://github.com/colinhacks/zod/pull/6548)) — [@colinhacks](https://github.com/colinhacks)
- [`62e6624b`](https://github.com/colinhacks/zod/commit/62e6624b) feat(v4): добавить `.validate()` и `.validateAsync()` в Zod Classic ([#6547](https://github.com/colinhacks/zod/pull/6547)) — [@colinhacks](https://github.com/colinhacks)
- [`cafbee47`](https://github.com/colinhacks/zod/commit/cafbee47) fix(v4): разбирать рекурсивные схемы, построенные фабрикой ([#6530](https://github.com/colinhacks/zod/pull/6530)) — [@colinhacks](https://github.com/colinhacks)
- [`4d730882`](https://github.com/colinhacks/zod/commit/4d730882) Освобождать разобранный ввод, как только неудачный safeParse строит свою ошибку ([#6543](https://github.com/colinhacks/zod/pull/6543)) — [@colinhacks](https://github.com/colinhacks)
- [`90269c60`](https://github.com/colinhacks/zod/commit/90269c60) Не включать ключи обратного отображения числового TS-перечисления в `.options` ([#6542](https://github.com/colinhacks/zod/pull/6542)) — [@colinhacks](https://github.com/colinhacks)
- [`18e71c71`](https://github.com/colinhacks/zod/commit/18e71c71) Переименовать помощник `process` в JSON Schema, чтобы полифилы бандлеров не конфликтовали ([#6541](https://github.com/colinhacks/zod/pull/6541)) — [@colinhacks](https://github.com/colinhacks)
- [`68aca3dc`](https://github.com/colinhacks/zod/commit/68aca3dc) docs: охватить поверхность API 4.5, которая так и не попала в справочник — [@colinhacks](https://github.com/colinhacks)
- [`eca96871`](https://github.com/colinhacks/zod/commit/eca96871) fix(v4): проверять шесть ключевых слов JSON Schema, которые fromJSONSchema молча отбрасывал ([#6535](https://github.com/colinhacks/zod/pull/6535)) — [@colinhacks](https://github.com/colinhacks)
- [`81ded991`](https://github.com/colinhacks/zod/commit/81ded991) perf: отвечать `z.validate` из скомпилированного быстрого пути при неверном вводе ([#6538](https://github.com/colinhacks/zod/pull/6538)) — [@colinhacks](https://github.com/colinhacks)
- [`51caf010`](https://github.com/colinhacks/zod/commit/51caf010) refactor: свести `cachedInternal` обратно в `cached` ([#6540](https://github.com/colinhacks/zod/pull/6540)) — [@colinhacks](https://github.com/colinhacks)
- [`abfb3897`](https://github.com/colinhacks/zod/commit/abfb3897) feat(v4): сделать `z.properties()` схемой и дать `z.instanceof()` метод `.properties()` ([#6536](https://github.com/colinhacks/zod/pull/6536)) — [@colinhacks](https://github.com/colinhacks)
- [`69f2a7ff`](https://github.com/colinhacks/zod/commit/69f2a7ff) Свести нормализатор toZod и перенести его документацию в справочник API ([#6539](https://github.com/colinhacks/zod/pull/6539)) — [@colinhacks](https://github.com/colinhacks)
- [`bf990216`](https://github.com/colinhacks/zod/commit/bf990216) perf: перенести аксессор `util.cached` в прототип ([#6537](https://github.com/colinhacks/zod/pull/6537)) — [@colinhacks](https://github.com/colinhacks)
- [`bec73bea`](https://github.com/colinhacks/zod/commit/bec73bea) perf(v4): строить ошибку safeParse при первом чтении ([#6519](https://github.com/colinhacks/zod/pull/6519)) — [@colinhacks](https://github.com/colinhacks)
- [`07c43e2a`](https://github.com/colinhacks/zod/commit/07c43e2a) Сделать регулярные выражения base64 во время выполнения линейными, чтобы составные пути разбора не переполнялись ([#6534](https://github.com/colinhacks/zod/pull/6534)) — [@colinhacks](https://github.com/colinhacks)
- [`bc1157e7`](https://github.com/colinhacks/zod/commit/bc1157e7) docs: использовать пример с Response для `z.properties()` — [@colinhacks](https://github.com/colinhacks)
- [`2ec972ec`](https://github.com/colinhacks/zod/commit/2ec972ec) refactor: свести нормализатор листьев enum в toZod к фиктивному объединению ([#6533](https://github.com/colinhacks/zod/pull/6533)) — [@colinhacks](https://github.com/colinhacks)
- [`68a609ac`](https://github.com/colinhacks/zod/commit/68a609ac) Расширить литеральные входы в типах проверки свойств ([#6520](https://github.com/colinhacks/zod/pull/6520)) — [@colinhacks](https://github.com/colinhacks)
- [`0227e53d`](https://github.com/colinhacks/zod/commit/0227e53d) docs: увеличить значок GitHub в пилюле звёзд до 20px — [@colinhacks](https://github.com/colinhacks)
- [`84dd3b0f`](https://github.com/colinhacks/zod/commit/84dd3b0f) perf: строить регулярные выражения шаблонов литералов и перечислений лениво ([#6531](https://github.com/colinhacks/zod/pull/6531)) — [@colinhacks](https://github.com/colinhacks)
- [`f83ab511`](https://github.com/colinhacks/zod/commit/f83ab511) fix(v4): отвергать строки только из компонентов в `z.emoji()` ([#6532](https://github.com/colinhacks/zod/pull/6532)) — [@colinhacks](https://github.com/colinhacks)
- [`74f9a6d3`](https://github.com/colinhacks/zod/commit/74f9a6d3) docs: убрать блок enum toZod из основ и зафиксировать правило курирования страницы в комментарии — [@colinhacks](https://github.com/colinhacks)
- [`a2a019a5`](https://github.com/colinhacks/zod/commit/a2a019a5) Принимать цели типа enum в `z.toZod` ([#6528](https://github.com/colinhacks/zod/pull/6528)) — [@colinhacks](https://github.com/colinhacks)
- [`319f47f4`](https://github.com/colinhacks/zod/commit/319f47f4) Породить шаблон base64url с учётом длины в toJSONSchema ([#6527](https://github.com/colinhacks/zod/pull/6527)) — [@colinhacks](https://github.com/colinhacks)
- [`08ba069e`](https://github.com/colinhacks/zod/commit/08ba069e) perf(v4): читать цифры Луна через charCodeAt вместо индексации строки ([#6529](https://github.com/colinhacks/zod/pull/6529)) — [@colinhacks](https://github.com/colinhacks)
- [`1ec6b7c5`](https://github.com/colinhacks/zod/commit/1ec6b7c5) docs: добавить RSS-ленту в блог по адресу `/blog/rss.xml` — [@colinhacks](https://github.com/colinhacks)
- [`b801439b`](https://github.com/colinhacks/zod/commit/b801439b) bench: добавить typebox (скомпилированный и динамический) в кросс-библиотечный стенд moltar — [@colinhacks](https://github.com/colinhacks)
- [`7ae49d64`](https://github.com/colinhacks/zod/commit/7ae49d64) docs: убрать круг вокруг значка GitHub в пилюле звёзд и отцентрировать его на дуге пилюли — [@colinhacks](https://github.com/colinhacks)
- [`93f3ab32`](https://github.com/colinhacks/zod/commit/93f3ab32) docs: заменить значок GitHub в навбаре блога на пилюлю со счётчиком звёзд — [@colinhacks](https://github.com/colinhacks)
- [`fb2fedfd`](https://github.com/colinhacks/zod/commit/fb2fedfd) docs: ужать врезку на графике памяти, добавить отступы холсту, заменить на «less memory» — [@colinhacks](https://github.com/colinhacks)
- [`ff56a551`](https://github.com/colinhacks/zod/commit/ff56a551) docs: отцентрировать подписи врезки на графике памяти и отодвинуть их от числа — [@colinhacks](https://github.com/colinhacks)
- [`8cd1250f`](https://github.com/colinhacks/zod/commit/8cd1250f) docs: отцентрировать подписи врезки на графике памяти — [@colinhacks](https://github.com/colinhacks)
- [`3195ed01`](https://github.com/colinhacks/zod/commit/3195ed01) docs: подписать график памяти так же, как график компиляции — [@colinhacks](https://github.com/colinhacks)
- [`a6b49390`](https://github.com/colinhacks/zod/commit/a6b49390) Помечать внутренности компиляции как `@internal` вместо их скрытия ([#6518](https://github.com/colinhacks/zod/pull/6518)) — [@colinhacks](https://github.com/colinhacks)
- [`40b4d0b3`](https://github.com/colinhacks/zod/commit/40b4d0b3) fix(ci): читать последнюю версию zod через npm view при выборе dist-tag для бэкфилла — [@colinhacks](https://github.com/colinhacks)
- [`5ff95665`](https://github.com/colinhacks/zod/commit/5ff95665) Прекратить реэкспорт внутренностей компиляции из `zod/v4/core` ([#6511](https://github.com/colinhacks/zod/pull/6511)) — [@colinhacks](https://github.com/colinhacks)
- [`f412178d`](https://github.com/colinhacks/zod/commit/f412178d) ci: публиковать `@zod/mini` в JSR синхронно с npm ([#6510](https://github.com/colinhacks/zod/pull/6510)) — [@colinhacks](https://github.com/colinhacks)
- [`f3e7c72e`](https://github.com/colinhacks/zod/commit/f3e7c72e) fix(docs): рендерить страницу 404 документации внутри макета (doc) один раз — [@colinhacks](https://github.com/colinhacks)
- [`f3cb3644`](https://github.com/colinhacks/zod/commit/f3cb3644) docs: вывести блог на домашнюю страницу и в боковую панель — [@colinhacks](https://github.com/colinhacks)
- [`cd4f9a67`](https://github.com/colinhacks/zod/commit/cd4f9a67) perf(v4): сообщать об issue Standard Schema без создания `ZodError` ([#6509](https://github.com/colinhacks/zod/pull/6509)) — [@colinhacks](https://github.com/colinhacks)
- [`43b9bfc5`](https://github.com/colinhacks/zod/commit/43b9bfc5) docs: убрать раздел о связанных методах со страницы пакета Zod — [@colinhacks](https://github.com/colinhacks)
- [`70eb2c07`](https://github.com/colinhacks/zod/commit/70eb2c07) docs: убрать раздел о признаках и пункт о компиляции — [@colinhacks](https://github.com/colinhacks)
- [`1c0bce0c`](https://github.com/colinhacks/zod/commit/1c0bce0c) docs: перенести графики и разобранные примеры 4.5 на страницы документации — [@colinhacks](https://github.com/colinhacks)
- [`a0898b4b`](https://github.com/colinhacks/zod/commit/a0898b4b) ci: ждать публикацию npm часами, а не десять минут ([#6502](https://github.com/colinhacks/zod/pull/6502)) — [@colinhacks](https://github.com/colinhacks)
- [`c46eeff0`](https://github.com/colinhacks/zod/commit/c46eeff0) chore: сузить общие комментарии biome-ignore ([#6504](https://github.com/colinhacks/zod/pull/6504)) — [@pullfrog[bot]](https://github.com/pullfrog[bot])
- [`c7ec94d3`](https://github.com/colinhacks/zod/commit/c7ec94d3) ci: проверять синхронность zod и `@zod/mini` в npm после каждой публикации ([#6507](https://github.com/colinhacks/zod/pull/6507)) — [@colinhacks](https://github.com/colinhacks)
- [`81065739`](https://github.com/colinhacks/zod/commit/81065739) chore(docs): собирать с Turbopack — [@colinhacks](https://github.com/colinhacks)
- [`abd41adb`](https://github.com/colinhacks/zod/commit/abd41adb) docs(wiki): перенести планы и сравнения в игнорируемый git каталог `internal/` ([#6506](https://github.com/colinhacks/zod/pull/6506)) — [@colinhacks](https://github.com/colinhacks)
- [`2956c4c2`](https://github.com/colinhacks/zod/commit/2956c4c2) chore(mini): синхронизировать `@zod/mini` до 4.5.4 — [@colinhacks](https://github.com/colinhacks)
- [`8ce9e8d5`](https://github.com/colinhacks/zod/commit/8ce9e8d5) feat(mini): публиковать Zod Mini как отдельный пакет `@zod/mini` ([#6491](https://github.com/colinhacks/zod/pull/6491)) — [@colinhacks](https://github.com/colinhacks)
- [`93186cab`](https://github.com/colinhacks/zod/commit/93186cab) docs(wiki): убрать бенчмарк zod-compiler ([#6505](https://github.com/colinhacks/zod/pull/6505)) — [@colinhacks](https://github.com/colinhacks)
- [`908c9e17`](https://github.com/colinhacks/zod/commit/908c9e17) fix(docs): повторять запрос звёзд GitHub и логировать реальный статус — [@colinhacks](https://github.com/colinhacks)

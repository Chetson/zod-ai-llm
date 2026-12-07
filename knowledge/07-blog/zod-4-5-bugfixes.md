---
title: "Zod 4.5: исправления и коммиты"
description: "Список исправлений ошибок и ссылки на коммиты релиза Zod 4.5."
source: "https://zod.dev/blog/zod-4-5"
category: "blog"
tags:
  - zod
  - blog
  - zod-4-5
  - bugfixes
---

## Исправления ошибок

Все они устраняют проблемы корректности (soundness), поэтому схема, которая полагалась на старое поведение, теперь может отклонять входные данные, которые раньше принимала.

### ⚠️ `z.iso.datetime()` требует секунды

RFC 3339 требует указывать секунды. `z.iso.datetime()` и `z.iso.datetime({ offset: true })` больше не принимают входные данные с точностью до минут, например `2020-01-01T06:15Z`. `local: true` по-прежнему допускает `2020-01-01T06:15`, поскольку datetime без указания зоны в любом случае выходит за рамки RFC 3339. ([#6457](https://github.com/colinhacks/zod/pull/6457))

```ts
z.iso.datetime().parse("2020-01-01T06:15:00Z"); // ✅
z.iso.datetime().parse("2020-01-01T06:15Z");    // ❌ was accepted in 4.4
```

Чтобы принимать обе формы, объедините две точности через union:

```ts
z.union([z.iso.datetime(), z.iso.datetime({ precision: -1 })]);
```

### ⚠️ Длина строки считается в кодовых точках

`.min()`, `.max()` и `.length()` считали кодовые единицы UTF-16, поэтому `z.string().max(5)` отклонял пять эмодзи. Теперь они считают кодовые точки Unicode — так же, как любой потребитель ограничения длины вне JS (Postgres, MySQL, Go, Python, а также `maxLength`, который выдаёт `z.toJSONSchema()`). `.max()` только ослабляет проверку; `.min()` и `.length()` усиливают её для астральных символов. Графемы не изменились — последовательность ZWJ по-прежнему состоит из нескольких кодовых точек. ([#6441](https://github.com/colinhacks/zod/pull/6441))

```ts
z.string().max(5).parse("😀😀😀😀😀"); // was too_big, now passes
z.string().min(5).parse("😀😀😀");     // was fine, now too_small
```

Закрывает [#3355](https://github.com/colinhacks/zod/issues/3355).

### ⚠️ Ключи record и пересечения соответствуют TypeScript

Схема ключа record теперь управляет только теми ключами, которые ей соответствуют, — так же, как TypeScript обращается с сигнатурой индекса. Пересечение объекта с record, ключи которого заданы шаблоном, больше не отклоняет собственные ключи объекта. ([#6412](https://github.com/colinhacks/zod/pull/6412))

```ts
z.object({ name: z.string() })
  .and(z.record(z.string().regex(/^S_/), z.string()))
  .parse({ name: "a", S_a: "s" });
// 4.4: throws invalid_key on "name"
// 4.5: { name: "a", S_a: "s" }
```

Отдельно: ошибка `unrecognized_keys` больше не прерывает схему, из которой она возникла, поэтому строгий объект с лишним ключом *и* неверным значением теперь сообщает об обеих проблемах, а не только о первой. Закрывает [#2200](https://github.com/colinhacks/zod/issues/2200), [#2573](https://github.com/colinhacks/zod/issues/2573), [#4017](https://github.com/colinhacks/zod/issues/4017), [#5663](https://github.com/colinhacks/zod/issues/5663).

### ⚠️ `__proto__` всегда удаляется

Парсеры объектов и record теперь удаляют ключ `__proto__`, независимо от того, пришёл ли он из входных данных, объявлен ли схемой или получен в результате преобразования ключа record. Ключ, который схема ключа record *нормализует* в `__proto__`, также удаляется. `.strict()` сообщает о собственном ключе `__proto__` во входных данных как об `unrecognized_keys`, а не молча его проглатывает. Форматтеры ошибок и оба конвертера JSON Schema используют запись в собственные свойства, чтобы сегмент пути `toString` или `constructor` не мог попасть в `Object.prototype` ([#6213](https://github.com/colinhacks/zod/pull/6213), [#6367](https://github.com/colinhacks/zod/pull/6367), [#6346](https://github.com/colinhacks/zod/pull/6346)). ([#6386](https://github.com/colinhacks/zod/pull/6386), [#6354](https://github.com/colinhacks/zod/pull/6354), [#6355](https://github.com/colinhacks/zod/pull/6355), [#6221](https://github.com/colinhacks/zod/pull/6221))

### ⚠️ Более строгие строковые форматы

- `z.ipv6()` выполнял валидацию, передавая строку в `new URL()`, из-за чего проходили `::@1\` и `::1\n`. Теперь он проверяет алфавит адреса напрямую ([#6442](https://github.com/colinhacks/zod/pull/6442)).
- `z.ulid()` ограничивает первый символ диапазоном `0`–`7`; всё, что выше, переполняет 48-битную метку времени. Фикстура, которая не начинается с настоящей метки времени, например с ведущей буквы, теперь отклоняется ([#6095](https://github.com/colinhacks/zod/pull/6095)).
- `z.httpUrl()` применяет ограничения длины хоста из RFC 1035, как и `z.hostname()` ([#6035](https://github.com/colinhacks/zod/pull/6035)).
- `z.emoji()` больше не выполняет экспоненциальный бэктрекинг при неудачном совпадении ([#6347](https://github.com/colinhacks/zod/pull/6347)).
- `z.string().includes(sub, { position: N })` выдаёт шаблон JSON Schema, который допускает *как минимум* N ведущих символов, что соответствует `String.prototype.includes` ([#6024](https://github.com/colinhacks/zod/pull/6024)).

## Коммиты

В Zod 4.5 вошло 155 коммитов. Спасибо всем, кто внёс вклад: [@dokson](https://github.com/dokson), [@deepshekhardas](https://github.com/deepshekhardas), [@zirkelc](https://github.com/zirkelc), [@francisjohnjohnston-web](https://github.com/francisjohnjohnston-web), [@MerlijnW70](https://github.com/MerlijnW70), [@codinsonn](https://github.com/codinsonn), [@oimo23](https://github.com/oimo23), [@JSap0914](https://github.com/JSap0914), [@zelinewang](https://github.com/zelinewang), [@abhishek-chaudhary2003](https://github.com/abhishek-chaudhary2003), [@spokodev](https://github.com/spokodev), [@Mohammad-Faiz-Cloud-Engineer](https://github.com/Mohammad-Faiz-Cloud-Engineer), [@hamed-bavar](https://github.com/hamed-bavar), [@MGPOCKY](https://github.com/MGPOCKY), [@ChiChuRita](https://github.com/ChiChuRita), [@dinwwwh](https://github.com/dinwwwh), [@thristhart](https://github.com/thristhart), [@tsmartin9](https://github.com/tsmartin9), [@vedanshshetti](https://github.com/vedanshshetti), [@belicam](https://github.com/belicam), [@frastefanini](https://github.com/frastefanini), [@andersk](https://github.com/andersk), [@musaddiq-rafi](https://github.com/musaddiq-rafi), [@tachmyratsaparmyradov](https://github.com/tachmyratsaparmyradov), [@arvindfroi](https://github.com/arvindfroi), [@KUMachine](https://github.com/KUMachine), [@spidersouris](https://github.com/spidersouris), [@catdalfonso](https://github.com/catdalfonso), [@mneetika](https://github.com/mneetika), [@gwagjiug](https://github.com/gwagjiug), [@MahinAnowar](https://github.com/MahinAnowar), [@MaksZhukov](https://github.com/MaksZhukov), [@emmayusufu](https://github.com/emmayusufu), [@agcty](https://github.com/agcty), [@devareddy05](https://github.com/devareddy05), [@Vish05](https://github.com/Vish05), [@yamcodes](https://github.com/yamcodes), [@mattiasahlsen](https://github.com/mattiasahlsen), [@samchungy](https://github.com/samchungy), [@ozzyfromspace](https://github.com/ozzyfromspace), [@udohjeremiah](https://github.com/udohjeremiah), [@patrickwehbe](https://github.com/patrickwehbe), [@gajus](https://github.com/gajus), [@Harm-Nullix](https://github.com/Harm-Nullix), [@thwbh](https://github.com/thwbh), [@IdanGonen](https://github.com/IdanGonen), [@irfanfandi](https://github.com/irfanfandi), [@JuerGenie](https://github.com/JuerGenie), [@marcalexiei](https://github.com/marcalexiei), [@itsahmedbilal](https://github.com/itsahmedbilal), [@DucMinhNe](https://github.com/DucMinhNe), [@meliharik](https://github.com/meliharik).

- [`9782f87c`](https://github.com/colinhacks/zod/commit/9782f87c) perf(v4): валидация без построения выходного значения и без перевода схем в режим словаря ([#6480](https://github.com/colinhacks/zod/pull/6480)) by [@colinhacks](https://github.com/colinhacks)
- [`773a4867`](https://github.com/colinhacks/zod/commit/773a4867) refactor(v4): объявление членов трейта на $constructor ([#6478](https://github.com/colinhacks/zod/pull/6478)) by [@colinhacks](https://github.com/colinhacks)
- [`68fb3f13`](https://github.com/colinhacks/zod/commit/68fb3f13) feat(v4): z.compile() теперь выполняет откат вместо выброса исключения ([#6479](https://github.com/colinhacks/zod/pull/6479)) by [@colinhacks](https://github.com/colinhacks)
- [`37b01501`](https://github.com/colinhacks/zod/commit/37b01501) feat(v4): добавлены z.isValid и z.isValidAsync ([#6471](https://github.com/colinhacks/zod/pull/6471)) by [@colinhacks](https://github.com/colinhacks)
- [`749f5452`](https://github.com/colinhacks/zod/commit/749f5452) docs: fullproduct.dev добавлен на страницу экосистемы v4 ([#6001](https://github.com/colinhacks/zod/pull/6001)) by [@codinsonn](https://github.com/codinsonn)
- [`24cdb7fd`](https://github.com/colinhacks/zod/commit/24cdb7fd) perf(v4): привязки fastpass замыкаются в скомпилированный парсер ([#6464](https://github.com/colinhacks/zod/pull/6464)) by [@colinhacks](https://github.com/colinhacks)
- [`8d896186`](https://github.com/colinhacks/zod/commit/8d896186) fix(v4): больше не выдаётся multipleOf, который отклоняется JSON Schema ([#6468](https://github.com/colinhacks/zod/pull/6468)) by [@colinhacks](https://github.com/colinhacks)
- [`43f729db`](https://github.com/colinhacks/zod/commit/43f729db) feat(v4): элементы кортежа (tuple) становятся необязательными с помощью .partial() ([#6465](https://github.com/colinhacks/zod/pull/6465)) by [@colinhacks](https://github.com/colinhacks)
- [`97edaf7d`](https://github.com/colinhacks/zod/commit/97edaf7d) fix(v4): safeParse больше не выбрасывает исключение при bigint multipleOf(0n) ([#6466](https://github.com/colinhacks/zod/pull/6466)) by [@colinhacks](https://github.com/colinhacks)
- [`21a6f0cb`](https://github.com/colinhacks/zod/commit/21a6f0cb) feat(v4): z.nanoid() принимает пользовательскую длину ([#4004](https://github.com/colinhacks/zod/pull/4004)) by [@oimo23](https://github.com/oimo23)
- [`9d5b20ef`](https://github.com/colinhacks/zod/commit/9d5b20ef) fix(v4): первый символ ULID ограничен диапазоном [0-7] ([#6095](https://github.com/colinhacks/zod/pull/6095)) by [@JSap0914](https://github.com/JSap0914)
- [`1cf9cd09`](https://github.com/colinhacks/zod/commit/1cf9cd09) docs: зафиксировано, что карты ошибок выполняются при каждом разборе, и как переводить при рендеринге by [@colinhacks](https://github.com/colinhacks)
- [`7ce3e77d`](https://github.com/colinhacks/zod/commit/7ce3e77d) fix(v4): внутренняя схема обёртки выполняется на собственных данных ([#6462](https://github.com/colinhacks/zod/pull/6462)) by [@colinhacks](https://github.com/colinhacks)
- [`7b612b53`](https://github.com/colinhacks/zod/commit/7b612b53) fix(v4): пересечение объектных схем сводится в один объект ([#6461](https://github.com/colinhacks/zod/pull/6461)) by [@colinhacks](https://github.com/colinhacks)
- [`1c43b774`](https://github.com/colinhacks/zod/commit/1c43b774) docs(v4): зафиксировано, почему путь отказа не стоит компилировать by [@colinhacks](https://github.com/colinhacks)
- [`badf0b78`](https://github.com/colinhacks/zod/commit/badf0b78) fix(v4): контекст catch строится из входных данных, на которых произошёл сбой ([#6192](https://github.com/colinhacks/zod/pull/6192)) by [@zelinewang](https://github.com/zelinewang)
- [`a87ac366`](https://github.com/colinhacks/zod/commit/a87ac366) fix(v4)!: форматы number и bigint различаются на уровне типов ([#6052](https://github.com/colinhacks/zod/pull/6052)) by [@abhishek-chaudhary2003](https://github.com/abhishek-chaudhary2003)
- [`6726c1dd`](https://github.com/colinhacks/zod/commit/6726c1dd) docs: зафиксировано, как z.input и z.output работают с преобразованиями и обёртками by [@colinhacks](https://github.com/colinhacks)
- [`7cfc0122`](https://github.com/colinhacks/zod/commit/7cfc0122) fix(v4): сохранённое значение обёртки остаётся только на той стороне, к которой относится by [@colinhacks](https://github.com/colinhacks)
- [`a825c1b0`](https://github.com/colinhacks/zod/commit/a825c1b0) fix(v4): пустые enum и литералы не совпадают ни с чем ([#6459](https://github.com/colinhacks/zod/pull/6459)) by [@colinhacks](https://github.com/colinhacks)
- [`7c070db9`](https://github.com/colinhacks/zod/commit/7c070db9) feat(v4): схема функции доступна в результатах .implement() ([#6267](https://github.com/colinhacks/zod/pull/6267)) by [@deepshekhardas](https://github.com/deepshekhardas)
- [`3a496968`](https://github.com/colinhacks/zod/commit/3a496968) fix(v4): входные ключи record становятся необязательными, когда значение может их заполнить ([#6460](https://github.com/colinhacks/zod/pull/6460)) by [@colinhacks](https://github.com/colinhacks)
- [`53cec2a0`](https://github.com/colinhacks/zod/commit/53cec2a0) fix(v4): z.input вычисляется за пределами преобразования preprocess by [@colinhacks](https://github.com/colinhacks)
- [`2125d30c`](https://github.com/colinhacks/zod/commit/2125d30c) fix(v4): multipleOf принимает точные десятичные кратные ([#6223](https://github.com/colinhacks/zod/pull/6223)) by [@spokodev](https://github.com/spokodev)
- [`168122fc`](https://github.com/colinhacks/zod/commit/168122fc) fix(v4): собственные проверки pipe сохраняются в z.output by [@colinhacks](https://github.com/colinhacks)
- [`51a1368a`](https://github.com/colinhacks/zod/commit/51a1368a) fix(v4): шаблон includes(position) совпадает с позиции смещения или после неё ([#6024](https://github.com/colinhacks/zod/pull/6024)) by [@francisjohnjohnston-web](https://github.com/francisjohnjohnston-web)
- [`72a05c4f`](https://github.com/colinhacks/zod/commit/72a05c4f) feat(v4): truthy/falsy/case для stringbool доступны через _zod.bag ([#6357](https://github.com/colinhacks/zod/pull/6357)) by [@hamed-bavar](https://github.com/hamed-bavar)
- [`036b39f4`](https://github.com/colinhacks/zod/commit/036b39f4) fix(v4)!: секунды обязательны, если datetime содержит Z или смещение ([#6457](https://github.com/colinhacks/zod/pull/6457)) by [@colinhacks](https://github.com/colinhacks)
- [`5825605e`](https://github.com/colinhacks/zod/commit/5825605e) perf(v4): пропуск немедленного захвата стека при создании ZodError ([#6450](https://github.com/colinhacks/zod/pull/6450)) by [@colinhacks](https://github.com/colinhacks)
- [`d85472c4`](https://github.com/colinhacks/zod/commit/d85472c4) feat(v4): поддержка объявленных символьных ключей в z.object() ([#6448](https://github.com/colinhacks/zod/pull/6448)) by [@colinhacks](https://github.com/colinhacks)
- [`d4108872`](https://github.com/colinhacks/zod/commit/d4108872) fix(v4): исправлены ключевые слова форматов даты и времени в обоих направлениях JSON Schema ([#6452](https://github.com/colinhacks/zod/pull/6452)) by [@colinhacks](https://github.com/colinhacks)
- [`555e5f46`](https://github.com/colinhacks/zod/commit/555e5f46) Добавлен помощник z.toZod ([#5913](https://github.com/colinhacks/zod/pull/5913)) by [@colinhacks](https://github.com/colinhacks)
- [`e0e51a55`](https://github.com/colinhacks/zod/commit/e0e51a55) docs(v4): комментарии о компиляции сокращены до того, что они объясняют ([#6449](https://github.com/colinhacks/zod/pull/6449)) by [@colinhacks](https://github.com/colinhacks)
- [`6574e784`](https://github.com/colinhacks/zod/commit/6574e784) fix(v4): catch больше не воскрешает проблемы, уже урегулированные optional ([#6440](https://github.com/colinhacks/zod/pull/6440)) by [@colinhacks](https://github.com/colinhacks)
- [`937b5d01`](https://github.com/colinhacks/zod/commit/937b5d01) perf(v4): префиксы путей проблем на месте в пути отказа JIT объекта ([#6445](https://github.com/colinhacks/zod/pull/6445)) by [@colinhacks](https://github.com/colinhacks)
- [`b63db248`](https://github.com/colinhacks/zod/commit/b63db248) fix(v4): кэшированные проблемы мемоизированного узла остаются приватными для кэша ([#6443](https://github.com/colinhacks/zod/pull/6443)) by [@colinhacks](https://github.com/colinhacks)
- [`6ec3d043`](https://github.com/colinhacks/zod/commit/6ec3d043) fix(resolution): предупреждения самого pnpm не попадают в снимок attw ([#6446](https://github.com/colinhacks/zod/pull/6446)) by [@colinhacks](https://github.com/colinhacks)
- [`830ba314`](https://github.com/colinhacks/zod/commit/830ba314) fix(v4): адрес валидируется и возвращается именно проверенная строка ([#6442](https://github.com/colinhacks/zod/pull/6442)) by [@colinhacks](https://github.com/colinhacks)
- [`f101d8ca`](https://github.com/colinhacks/zod/commit/f101d8ca) Сохранение мест вызова в трассировках стека разбора ([#5910](https://github.com/colinhacks/zod/pull/5910)) by [@colinhacks](https://github.com/colinhacks)
- [`6c77d028`](https://github.com/colinhacks/zod/commit/6c77d028) feat: простые объединения anyOf сжимаются в массив type в toJSONSchema ([#6339](https://github.com/colinhacks/zod/pull/6339)) by [@deepshekhardas](https://github.com/deepshekhardas)
- [`28e1ebd8`](https://github.com/colinhacks/zod/commit/28e1ebd8) fix(v4): длина строки измеряется в кодовых точках Unicode ([#6441](https://github.com/colinhacks/zod/pull/6441)) by [@colinhacks](https://github.com/colinhacks)
- [`060bc9f3`](https://github.com/colinhacks/zod/commit/060bc9f3) refactor: общие when-условия по умолчанию для проверок размера и длины ([#6394](https://github.com/colinhacks/zod/pull/6394)) by [@zirkelc](https://github.com/zirkelc)
- [`2848177d`](https://github.com/colinhacks/zod/commit/2848177d) docs: устаревшие flattened/formatted error указывают на существующий символ by [@colinhacks](https://github.com/colinhacks)
- [`3c2dee9e`](https://github.com/colinhacks/zod/commit/3c2dee9e) Добавлены проверки свойств для схем instanceof ([#5912](https://github.com/colinhacks/zod/pull/5912)) by [@colinhacks](https://github.com/colinhacks)
- [`87ffeb0f`](https://github.com/colinhacks/zod/commit/87ffeb0f) fix(v4): отсутствующий ключ на средней ступени ничего не предоставляет ([#6434](https://github.com/colinhacks/zod/pull/6434)) by [@colinhacks](https://github.com/colinhacks)
- [`7785fc82`](https://github.com/colinhacks/zod/commit/7785fc82) feat(v4): добавлен z.getDiscriminatedOption ([#5947](https://github.com/colinhacks/zod/pull/5947)) by [@dokson](https://github.com/dokson)
- [`0135c85a`](https://github.com/colinhacks/zod/commit/0135c85a) feat(v4): разрешена передача дополнительных аргументов в apply() ([#6337](https://github.com/colinhacks/zod/pull/6337)) by [@deepshekhardas](https://github.com/deepshekhardas)
- [`ca246d26`](https://github.com/colinhacks/zod/commit/ca246d26) fix(v4): удалена пустая ветвь альтернативы из шаблона datetime ([#6439](https://github.com/colinhacks/zod/pull/6439)) by [@colinhacks](https://github.com/colinhacks)
- [`e073d55b`](https://github.com/colinhacks/zod/commit/e073d55b) docs: z.iso.datetime() принимает подмножество ISO 8601, а не весь стандарт by [@colinhacks](https://github.com/colinhacks)
- [`d6ca12ae`](https://github.com/colinhacks/zod/commit/d6ca12ae) fix(v4): вывод рекурсивных опций геттера в discriminatedUnion ([#6422](https://github.com/colinhacks/zod/pull/6422)) by [@colinhacks](https://github.com/colinhacks)
- [`dc51404b`](https://github.com/colinhacks/zod/commit/dc51404b) Добавлен shorn в Zod Utilities ([#6398](https://github.com/colinhacks/zod/pull/6398)) by [@ChiChuRita](https://github.com/ChiChuRita)
- [`580111da`](https://github.com/colinhacks/zod/commit/580111da) docs: AOT-компиляция помечена как доступная только в canary by [@colinhacks](https://github.com/colinhacks)
- [`6b0dae79`](https://github.com/colinhacks/zod/commit/6b0dae79) docs: отмечено, что callback catch не изолируется by [@colinhacks](https://github.com/colinhacks)
- [`898c4461`](https://github.com/colinhacks/zod/commit/898c4461) refactor(v4): единая реализация URL для рантайма и скомпилированного кода by [@colinhacks](https://github.com/colinhacks)
- [`260e5d4b`](https://github.com/colinhacks/zod/commit/260e5d4b) fix(v4): callback catch больше не изолируется, что приводило к молчаливому расхождению by [@colinhacks](https://github.com/colinhacks)
- [`11c9268b`](https://github.com/colinhacks/zod/commit/11c9268b) revert(core): удалён прототип разбора exactOptional из #6432 ([#6438](https://github.com/colinhacks/zod/pull/6438)) by [@colinhacks](https://github.com/colinhacks)
- [`a38ab4a8`](https://github.com/colinhacks/zod/commit/a38ab4a8) fix(core): опускаемый дискриминатор заявляет undefined ([#6432](https://github.com/colinhacks/zod/pull/6432)) by [@colinhacks](https://github.com/colinhacks)
- [`c9ec89e0`](https://github.com/colinhacks/zod/commit/c9ec89e0) perf(core): удалены seal и WeakSet для каждого ключа из ленивых внутренних структур ([#6435](https://github.com/colinhacks/zod/pull/6435)) by [@colinhacks](https://github.com/colinhacks)
- [`3c9ca1d9`](https://github.com/colinhacks/zod/commit/3c9ca1d9) feat(json-schema): корневой $ref выдаётся, когда корневая схема имеет id ([#6029](https://github.com/colinhacks/zod/pull/6029)) by [@dinwwwh](https://github.com/dinwwwh)
- [`fa77a4d7`](https://github.com/colinhacks/zod/commit/fa77a4d7) feat(v4): z.compile — упреждающая компиляция схем ([#6085](https://github.com/colinhacks/zod/pull/6085)) by [@colinhacks](https://github.com/colinhacks)
- [`f300476d`](https://github.com/colinhacks/zod/commit/f300476d) fix(v4): карта ошибок схемы охватывает проблемы её собственных проверок ([#6426](https://github.com/colinhacks/zod/pull/6426)) by [@colinhacks](https://github.com/colinhacks)
- [`9f0a3d81`](https://github.com/colinhacks/zod/commit/9f0a3d81) fix(core): восстановлена семантика defineLazy, потерянная при переносе внутренних структур ([#6429](https://github.com/colinhacks/zod/pull/6429)) by [@colinhacks](https://github.com/colinhacks)
- [`604464c3`](https://github.com/colinhacks/zod/commit/604464c3) fix(locales): в da/nn/no/sv IP-адрес назывался диапазоном ([#6430](https://github.com/colinhacks/zod/pull/6430)) by [@colinhacks](https://github.com/colinhacks)
- [`7378e7cd`](https://github.com/colinhacks/zod/commit/7378e7cd) fix(locales): заполнены пропуски mac и Sizable.map и зафиксировано соответствие словарей ([#6427](https://github.com/colinhacks/zod/pull/6427)) by [@colinhacks](https://github.com/colinhacks)
- [`b1077f05`](https://github.com/colinhacks/zod/commit/b1077f05) perf(memory): производные внутренние структуры устанавливаются на прототип каждого конструктора ([#6415](https://github.com/colinhacks/zod/pull/6415)) by [@colinhacks](https://github.com/colinhacks)
- [`ccc15144`](https://github.com/colinhacks/zod/commit/ccc15144) fix(locales): ключ credit_card добавлен в семь локалей, где его не хватало ([#6424](https://github.com/colinhacks/zod/pull/6424)) by [@colinhacks](https://github.com/colinhacks)
- [`73bacbbb`](https://github.com/colinhacks/zod/commit/73bacbbb) fix(from-json-schema): удалена избыточная включающая граница для эксклюзивных диапазонов draft-04 ([#6022](https://github.com/colinhacks/zod/pull/6022)) by [@francisjohnjohnston-web](https://github.com/francisjohnjohnston-web)
- [`86b2e6da`](https://github.com/colinhacks/zod/commit/86b2e6da) docs: el и hr добавлены в список поддерживаемых локалей ([#6423](https://github.com/colinhacks/zod/pull/6423)) by [@colinhacks](https://github.com/colinhacks)
- [`45fdeda5`](https://github.com/colinhacks/zod/commit/45fdeda5) fix(v4): optin для refine преобразован в трёхуровневую лестницу, флаг fallback payload упразднён ([#6419](https://github.com/colinhacks/zod/pull/6419)) by [@colinhacks](https://github.com/colinhacks)
- [`5b34c0ce`](https://github.com/colinhacks/zod/commit/5b34c0ce) Улучшена португальская локализация и добавлен бразильский португальский (pt-BR) ([#6076](https://github.com/colinhacks/zod/pull/6076)) by [@thristhart](https://github.com/thristhart)
- [`dc1a40a5`](https://github.com/colinhacks/zod/commit/dc1a40a5) fix(locales): улучшен французский перевод ([#6120](https://github.com/colinhacks/zod/pull/6120)) by [@tsmartin9](https://github.com/tsmartin9)
- [`0175a043`](https://github.com/colinhacks/zod/commit/0175a043) feat(locales): добавлена поддержка локалей хинди и каннада ([#6315](https://github.com/colinhacks/zod/pull/6315)) by [@vedanshshetti](https://github.com/vedanshshetti)
- [`536ee3b0`](https://github.com/colinhacks/zod/commit/536ee3b0) Локали: добавлен словацкий язык (sk) ([#6041](https://github.com/colinhacks/zod/pull/6041)) by [@belicam](https://github.com/belicam)
- [`07b0c3d8`](https://github.com/colinhacks/zod/commit/07b0c3d8) fix: сохраняется явно заданный input проблемы superRefine ([#6053](https://github.com/colinhacks/zod/pull/6053)) by [@frastefanini](https://github.com/frastefanini)
- [`ba98071c`](https://github.com/colinhacks/zod/commit/ba98071c) feat: в ZodObject добавлен .exactPartial() ([#6065](https://github.com/colinhacks/zod/pull/6065)) by [@andersk](https://github.com/andersk)
- [`234c407d`](https://github.com/colinhacks/zod/commit/234c407d) feat(lang): добавлена бенгальская локаль ([#5974](https://github.com/colinhacks/zod/pull/5974)) by [@musaddiq-rafi](https://github.com/musaddiq-rafi)
- [`377cd9d7`](https://github.com/colinhacks/zod/commit/377cd9d7) feat(locales): добавлена туркменская локаль (tk) ([#6168](https://github.com/colinhacks/zod/pull/6168)) by [@tachmyratsaparmyradov](https://github.com/tachmyratsaparmyradov)
- [`69b6bb08`](https://github.com/colinhacks/zod/commit/69b6bb08) feat(locales): добавлена локаль норвежский нюнорск (nn) ([#6092](https://github.com/colinhacks/zod/pull/6092)) by [@arvindfroi](https://github.com/arvindfroi)
- [`33d82e6b`](https://github.com/colinhacks/zod/commit/33d82e6b) Добавлена локаль центральнокурдский (ckb) ([#6078](https://github.com/colinhacks/zod/pull/6078)) by [@KUMachine](https://github.com/KUMachine)
- [`06666fe2`](https://github.com/colinhacks/zod/commit/06666fe2) fix(fr): удалён дефис в «non-optionnel» ([#5999](https://github.com/colinhacks/zod/pull/5999)) by [@spidersouris](https://github.com/spidersouris)
- [`79cfedea`](https://github.com/colinhacks/zod/commit/79cfedea) feat(v4): схема-владелец доступна в проблемах, возникших из проверок ([#6420](https://github.com/colinhacks/zod/pull/6420)) by [@colinhacks](https://github.com/colinhacks)
- [`436b5da8`](https://github.com/colinhacks/zod/commit/436b5da8) docs: предложен граф скомпилированных конструкторов by [@colinhacks](https://github.com/colinhacks)
- [`eb4682c9`](https://github.com/colinhacks/zod/commit/eb4682c9) fix(json-schema): minItems кортежа вычисляется за пределами transform и catch в режиме input ([#6418](https://github.com/colinhacks/zod/pull/6418)) by [@colinhacks](https://github.com/colinhacks)
- [`4d6b5cd3`](https://github.com/colinhacks/zod/commit/4d6b5cd3) fix(json-schema): непредставимые значения по умолчанию направляются через `unrepresentable` by [@colinhacks](https://github.com/colinhacks)
- [`2abc9e05`](https://github.com/colinhacks/zod/commit/2abc9e05) docs: отмечено, что генератор JSON Schema читает статический optin ([#6417](https://github.com/colinhacks/zod/pull/6417)) by [@colinhacks](https://github.com/colinhacks)
- [`578e1cd0`](https://github.com/colinhacks/zod/commit/578e1cd0) feat(v4): поддержка format: "hostname" в fromJSONSchema ([#6305](https://github.com/colinhacks/zod/pull/6305)) by [@catdalfonso](https://github.com/catdalfonso)
- [`942bf8cb`](https://github.com/colinhacks/zod/commit/942bf8cb) feat(v4): разбор входных данных с циклическими ссылками ([#6387](https://github.com/colinhacks/zod/pull/6387)) by [@colinhacks](https://github.com/colinhacks)
- [`78b523f0`](https://github.com/colinhacks/zod/commit/78b523f0) fix(json-schema): свойства объекта preprocess остаются обязательными в режиме input ([#6133](https://github.com/colinhacks/zod/pull/6133)) by [@MerlijnW70](https://github.com/MerlijnW70)
- [`973b1b44`](https://github.com/colinhacks/zod/commit/973b1b44) fix(v4): значения catch выходного типа удаляются из входной JSON Schema ([#6409](https://github.com/colinhacks/zod/pull/6409)) by [@colinhacks](https://github.com/colinhacks)
- [`5e608851`](https://github.com/colinhacks/zod/commit/5e608851) feat(v4): добавлены z.deepPartial и рантайм-версии z.input / z.output ([#5928](https://github.com/colinhacks/zod/pull/5928)) by [@dokson](https://github.com/dokson)
- [`4e1720c8`](https://github.com/colinhacks/zod/commit/4e1720c8) fix(v4): ключи record и строгость пересечений согласованы с TypeScript ([#6412](https://github.com/colinhacks/zod/pull/6412)) by [@colinhacks](https://github.com/colinhacks)
- [`4cc4053d`](https://github.com/colinhacks/zod/commit/4cc4053d) fix: учитывается loose-режим для схем ключей закрытого record ([#6157](https://github.com/colinhacks/zod/pull/6157)) by [@pullfrog[bot]](https://github.com/pullfrog[bot])
- [`69be843f`](https://github.com/colinhacks/zod/commit/69be843f) fix(v4): fastpass JIT объекта больше не сохраняет значение проглоченной проблемы ([#6407](https://github.com/colinhacks/zod/pull/6407)) by [@colinhacks](https://github.com/colinhacks)
- [`b899cd17`](https://github.com/colinhacks/zod/commit/b899cd17) perf(json-schema): toJSONSchema(registry) линеен по размеру реестра ([#6408](https://github.com/colinhacks/zod/pull/6408)) by [@colinhacks](https://github.com/colinhacks)
- [`6074828e`](https://github.com/colinhacks/zod/commit/6074828e) fix(v4): propertyNames в fromJSONSchema сочетается с другими ключевыми словами объекта ([#6411](https://github.com/colinhacks/zod/pull/6411)) by [@colinhacks](https://github.com/colinhacks)
- [`d7b209f3`](https://github.com/colinhacks/zod/commit/d7b209f3) docs: врезка о веб-URL указывает на z.httpUrl() ([#6410](https://github.com/colinhacks/zod/pull/6410)) by [@colinhacks](https://github.com/colinhacks)
- [`611bd762`](https://github.com/colinhacks/zod/commit/611bd762) fix(mini): merge() принимает объектную схему, как в classic ([#6404](https://github.com/colinhacks/zod/pull/6404)) by [@colinhacks](https://github.com/colinhacks)
- [`b53e53cc`](https://github.com/colinhacks/zod/commit/b53e53cc) fix(v4): флаг exact используется в сообщениях too_small/too_big английской локали ([#6177](https://github.com/colinhacks/zod/pull/6177)) by [@pullfrog[bot]](https://github.com/pullfrog[bot])
- [`421cc9a5`](https://github.com/colinhacks/zod/commit/421cc9a5) fix(json-schema): токены JSON Pointer разэкранируются при разрешении $ref ([#6402](https://github.com/colinhacks/zod/pull/6402)) by [@colinhacks](https://github.com/colinhacks)
- [`4c27fe87`](https://github.com/colinhacks/zod/commit/4c27fe87) fix(v4): z.xor() выдаёт отдельную ошибку, когда совпадает несколько вариантов ([#6376](https://github.com/colinhacks/zod/pull/6376)) by [@colinhacks](https://github.com/colinhacks)
- [`a106fbe7`](https://github.com/colinhacks/zod/commit/a106fbe7) fix(v4): кортежи fromJSONSchema по умолчанию открыты ([#6020](https://github.com/colinhacks/zod/pull/6020)) by [@mneetika](https://github.com/mneetika)
- [`e8034eba`](https://github.com/colinhacks/zod/commit/e8034eba) fix(v4): prefixItems/items из draft-7 учитывают minItems в fromJSONSchema ([#6201](https://github.com/colinhacks/zod/pull/6201)) by [@pullfrog[bot]](https://github.com/pullfrog[bot])
- [`784e5c26`](https://github.com/colinhacks/zod/commit/784e5c26) fix(v4): бандлеры могут удалять локали из импорта по умолчанию при tree-shaking ([#6384](https://github.com/colinhacks/zod/pull/6384)) by [@colinhacks](https://github.com/colinhacks)
- [`97edd70a`](https://github.com/colinhacks/zod/commit/97edd70a) fix(toJSONSchema): ограничивается длина закрытого кортежа ([#6194](https://github.com/colinhacks/zod/pull/6194)) by [@pullfrog[bot]](https://github.com/pullfrog[bot])
- [`f150020d`](https://github.com/colinhacks/zod/commit/f150020d) fix(v4): нестроковые значения enum экранируются в шаблонах литералов шаблонных строк ([#5934](https://github.com/colinhacks/zod/pull/5934)) by [@gwagjiug](https://github.com/gwagjiug)
- [`faf33a28`](https://github.com/colinhacks/zod/commit/faf33a28) fix: @deprecated отображается на реэкспортированных алиасах совместимости ([#6072](https://github.com/colinhacks/zod/pull/6072)) by [@MahinAnowar](https://github.com/MahinAnowar)
- [`3956224a`](https://github.com/colinhacks/zod/commit/3956224a) docs: указано, что метаданные имеют приоритет над сгенерированными ключевыми словами JSON Schema ([#6401](https://github.com/colinhacks/zod/pull/6401)) by [@colinhacks](https://github.com/colinhacks)
- [`a1904fc2`](https://github.com/colinhacks/zod/commit/a1904fc2) fix(v4): источник даты указывается для числовых границ min/max ([#6129](https://github.com/colinhacks/zod/pull/6129)) by [@MerlijnW70](https://github.com/MerlijnW70)
- [`bd18314c`](https://github.com/colinhacks/zod/commit/bd18314c) fix: зарезервированные символы JSON Pointer экранируются в $ref toJSONSchema (закрывает #6027) ([#6144](https://github.com/colinhacks/zod/pull/6144)) by [@MaksZhukov](https://github.com/MaksZhukov)
- [`2a5164f5`](https://github.com/colinhacks/zod/commit/2a5164f5) fix(v4): ограничения длины RFC 1035 применяются в regexes.domain ([#6035](https://github.com/colinhacks/zod/pull/6035)) by [@emmayusufu](https://github.com/emmayusufu)
- [`0e5bc4b1`](https://github.com/colinhacks/zod/commit/0e5bc4b1) fix(v4): additionalProperties:false соблюдается вместе с patternProperties в fromJSONSchema ([#6199](https://github.com/colinhacks/zod/pull/6199)) by [@pullfrog[bot]](https://github.com/pullfrog[bot])
- [`c8f06d36`](https://github.com/colinhacks/zod/commit/c8f06d36) fix(v4): уточнены ошибки бесконечных чисел ([#5906](https://github.com/colinhacks/zod/pull/5906)) by [@colinhacks](https://github.com/colinhacks)
- [`9a7ecc35`](https://github.com/colinhacks/zod/commit/9a7ecc35) fix(json-schema): принимаются числовые смещения RFC 3339 в формате date-time ([#6298](https://github.com/colinhacks/zod/pull/6298)) by [@agcty](https://github.com/agcty)
- [`0a76f3d7`](https://github.com/colinhacks/zod/commit/0a76f3d7) feat(v4): добавлен строковый формат z.creditCard() ([#5931](https://github.com/colinhacks/zod/pull/5931)) by [@dokson](https://github.com/dokson)
- [`bd6619c0`](https://github.com/colinhacks/zod/commit/bd6619c0) feat(json-schema): `unrepresentable` принимает функцию ([#6380](https://github.com/colinhacks/zod/pull/6380)) by [@colinhacks](https://github.com/colinhacks)
- [`9d20fdc3`](https://github.com/colinhacks/zod/commit/9d20fdc3) fix(v4): сохраняется сужение входного типа в z.preprocess ([#5967](https://github.com/colinhacks/zod/pull/5967)) by [@devareddy05](https://github.com/devareddy05)
- [`3063993a`](https://github.com/colinhacks/zod/commit/3063993a) perf(v4): потребление памяти на схему снижено примерно на 90% за счёт переноса методов в прототип ([#6318](https://github.com/colinhacks/zod/pull/6318)) by [@zirkelc](https://github.com/zirkelc)
- [`fd074106`](https://github.com/colinhacks/zod/commit/fd074106) feat(json-schema): `override` выполняется до ошибки unrepresentable ([#6391](https://github.com/colinhacks/zod/pull/6391)) by [@colinhacks](https://github.com/colinhacks)
- [`2715c12e`](https://github.com/colinhacks/zod/commit/2715c12e) fix(v4): английская локаль по умолчанию сохраняется в бандлах после tree-shaking ([#5959](https://github.com/colinhacks/zod/pull/5959)) by [@colinhacks](https://github.com/colinhacks)
- [`81d9fc6c`](https://github.com/colinhacks/zod/commit/81d9fc6c) docs: zod-form-action добавлен в экосистему ([#6314](https://github.com/colinhacks/zod/pull/6314)) by [@Vish05](https://github.com/Vish05)
- [`d86df5e0`](https://github.com/colinhacks/zod/commit/d86df5e0) docs: ArkEnv добавлен на страницу экосистемы ([#6203](https://github.com/colinhacks/zod/pull/6203)) by [@yamcodes](https://github.com/yamcodes)
- [`18b4ff99`](https://github.com/colinhacks/zod/commit/18b4ff99) docs(ecosystem): zodql добавлен в API Libraries ([#6227](https://github.com/colinhacks/zod/pull/6227)) by [@mattiasahlsen](https://github.com/mattiasahlsen)
- [`479d6f51`](https://github.com/colinhacks/zod/commit/479d6f51) Продвижение oxlint ([#6196](https://github.com/colinhacks/zod/pull/6196)) by [@samchungy](https://github.com/samchungy)
- [`85dba7e1`](https://github.com/colinhacks/zod/commit/85dba7e1) docs: задокументировано, что ключи объекта any/unknown обязательны ([#6388](https://github.com/colinhacks/zod/pull/6388)) by [@colinhacks](https://github.com/colinhacks)
- [`d24fb4c3`](https://github.com/colinhacks/zod/commit/d24fb4c3) fix: __proto__ последовательно удаляется из разобранных объектов ([#6386](https://github.com/colinhacks/zod/pull/6386)) by [@colinhacks](https://github.com/colinhacks)
- [`7708d447`](https://github.com/colinhacks/zod/commit/7708d447) perf(v4): ленивое создание ZodError ([#6316](https://github.com/colinhacks/zod/pull/6316)) by [@zirkelc](https://github.com/zirkelc)
- [`8ac9ae51`](https://github.com/colinhacks/zod/commit/8ac9ae51) fix(docs-v3): fallback SPA docsify отдаётся на Vercel ([#6378](https://github.com/colinhacks/zod/pull/6378)) by [@colinhacks](https://github.com/colinhacks)
- [`31384464`](https://github.com/colinhacks/zod/commit/31384464) fix(v4): завершено усиление защиты зарезервированных ключей ([#6371](https://github.com/colinhacks/zod/pull/6371)) by [@colinhacks](https://github.com/colinhacks)
- [`600c6909`](https://github.com/colinhacks/zod/commit/600c6909) docs: Attaform добавлен в экосистему ([#6188](https://github.com/colinhacks/zod/pull/6188)) by [@ozzyfromspace](https://github.com/ozzyfromspace)
- [`37c05fa5`](https://github.com/colinhacks/zod/commit/37c05fa5) docs(ecosystem): zod-to-mongo-schema переименован в zod-mongo-schema ([#6178](https://github.com/colinhacks/zod/pull/6178)) by [@udohjeremiah](https://github.com/udohjeremiah)
- [`badfdf08`](https://github.com/colinhacks/zod/commit/badfdf08) docs: тип ZodEnum для keyof() обновлён до формы v4 ([#6124](https://github.com/colinhacks/zod/pull/6124)) by [@patrickwehbe](https://github.com/patrickwehbe)
- [`e25b68e1`](https://github.com/colinhacks/zod/commit/e25b68e1) perf(v4): три мёртвых объявления удаляются при tree-shaking в esbuild ([#6381](https://github.com/colinhacks/zod/pull/6381)) by [@colinhacks](https://github.com/colinhacks)
- [`53397351`](https://github.com/colinhacks/zod/commit/53397351) docs(ecosystem): добавлен пункт zod-mongoose в Zod To X ([#6062](https://github.com/colinhacks/zod/pull/6062)) by [@Harm-Nullix](https://github.com/Harm-Nullix)
- [`dfa0deb1`](https://github.com/colinhacks/zod/commit/dfa0deb1) docs: tauri-typegen добавлен в экосистему ([#6032](https://github.com/colinhacks/zod/pull/6032)) by [@thwbh](https://github.com/thwbh)
- [`9c914ee8`](https://github.com/colinhacks/zod/commit/9c914ee8) docs: добавлены примеры динамических сообщений об ошибках и комбинированных уточнений для refine() ([#6002](https://github.com/colinhacks/zod/pull/6002)) by [@IdanGonen](https://github.com/IdanGonen)
- [`921649de`](https://github.com/colinhacks/zod/commit/921649de) fix(v4): formatError и treeifyError обрабатывают элементы пути с унаследованными именами ([#6367](https://github.com/colinhacks/zod/pull/6367)) by [@deepshekhardas](https://github.com/deepshekhardas)
- [`e7029aa4`](https://github.com/colinhacks/zod/commit/e7029aa4) fix(v4): собственный ключ __proto__ сообщается при .strict() ([#6221](https://github.com/colinhacks/zod/pull/6221)) by [@pullfrog[bot]](https://github.com/pullfrog[bot])
- [`9c540db8`](https://github.com/colinhacks/zod/commit/9c540db8) fix(v4): ключ record повторно проверяется после выполнения схемы ключа ([#6355](https://github.com/colinhacks/zod/pull/6355)) by [@colinhacks](https://github.com/colinhacks)
- [`8bb89ea4`](https://github.com/colinhacks/zod/commit/8bb89ea4) docs: .nonempty() добавлен в разделы Strings, Arrays, Sets и Maps ([#6056](https://github.com/colinhacks/zod/pull/6056)) by [@pullfrog[bot]](https://github.com/pullfrog[bot])
- [`599c0e41`](https://github.com/colinhacks/zod/commit/599c0e41) docs(ecosystem): добавлены `@chrock-studio/overload` и `@chrock-studio/zod-utils` ([#6040](https://github.com/colinhacks/zod/pull/6040)) by [@JuerGenie](https://github.com/JuerGenie)
- [`27a9036a`](https://github.com/colinhacks/zod/commit/27a9036a) docs(ecosystem): `eslint-plugin-zod` теперь называется `eslint-zod` ([#5975](https://github.com/colinhacks/zod/pull/5975)) by [@marcalexiei](https://github.com/marcalexiei)
- [`e177a0ee`](https://github.com/colinhacks/zod/commit/e177a0ee) docs(v4): задокументировано ломающее изменение coerce при отсутствующем ключе ([#5957](https://github.com/colinhacks/zod/pull/5957)) ([#5964](https://github.com/colinhacks/zod/pull/5964)) by [@dokson](https://github.com/dokson)
- [`66fba964`](https://github.com/colinhacks/zod/commit/66fba964) docs: показан z.instanceof со встроенными классами ([#6059](https://github.com/colinhacks/zod/pull/6059)) by [@itsahmedbilal](https://github.com/itsahmedbilal)
- [`2d90846a`](https://github.com/colinhacks/zod/commit/2d90846a) fix(docs): пример prefault сделан запускаемым ([#6063](https://github.com/colinhacks/zod/pull/6063)) by [@DucMinhNe](https://github.com/DucMinhNe)
- [`ead9fcb3`](https://github.com/colinhacks/zod/commit/ead9fcb3) fix(v4): объявленный ключ __proto__ записывается как собственное свойство ([#6354](https://github.com/colinhacks/zod/pull/6354)) by [@colinhacks](https://github.com/colinhacks)
- [`c58764c5`](https://github.com/colinhacks/zod/commit/c58764c5) docs: исправлен список помощников UUID во введении v4 ([#6214](https://github.com/colinhacks/zod/pull/6214)) by [@meliharik](https://github.com/meliharik)
- [`f238fbd2`](https://github.com/colinhacks/zod/commit/f238fbd2) fix: из регулярного выражения эмодзи удалён экспоненциальный бэктрекинг ([#6347](https://github.com/colinhacks/zod/pull/6347)) by [@colinhacks](https://github.com/colinhacks)
- [`e6c213ec`](https://github.com/colinhacks/zod/commit/e6c213ec) fix(json-schema): ключи __proto__ сохраняются как собственные свойства при преобразовании схем ([#6346](https://github.com/colinhacks/zod/pull/6346)) by [@colinhacks](https://github.com/colinhacks)
- [`573fcb75`](https://github.com/colinhacks/zod/commit/573fcb75) fix(errors): семантика собственных свойств используется во всех обходчиках дерева ошибок ([#6213](https://github.com/colinhacks/zod/pull/6213)) by [@pullfrog[bot]](https://github.com/pullfrog[bot])
- [`6f5e99fd`](https://github.com/colinhacks/zod/commit/6f5e99fd) fix(docs-v3): README.md переименован в home.md, чтобы Vercel его отдавал by [@colinhacks](https://github.com/colinhacks)
- [`bbc68f99`](https://github.com/colinhacks/zod/commit/bbc68f99) docs: врезки о прекращении поддержки Zod 3 смягчены до информационного тона by [@colinhacks](https://github.com/colinhacks)
- [`3fc9b25f`](https://github.com/colinhacks/zod/commit/3fc9b25f) docs: страница для авторов библиотек переориентирована на Zod 4; отмечено прекращение поддержки Zod 3 by [@colinhacks](https://github.com/colinhacks)
- [`f29f2a6d`](https://github.com/colinhacks/zod/commit/f29f2a6d) fix(v4): шаблон JSON Schema для cidrv6 соответствует рантайму ([#5945](https://github.com/colinhacks/zod/pull/5945)) by [@dokson](https://github.com/dokson)
- [`dfd8766b`](https://github.com/colinhacks/zod/commit/dfd8766b) fix(v4): разорван циклический импорт между classic-схемами и iso ([#5275](https://github.com/colinhacks/zod/pull/5275)) ([#5926](https://github.com/colinhacks/zod/pull/5926)) by [@dokson](https://github.com/dokson)
- [`fbe8ad1b`](https://github.com/colinhacks/zod/commit/fbe8ad1b) fix(v4): динамический `.catch()` разрешён при `unrepresentable: "any"` ([#5273](https://github.com/colinhacks/zod/pull/5273)) ([#5925](https://github.com/colinhacks/zod/pull/5925)) by [@dokson](https://github.com/dokson)

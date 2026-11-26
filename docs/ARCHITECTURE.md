# Архітектура

Система приймає текст планіметричної задачі про трикутник і виводить відповідь на шукане. Зараз реалізовано
препроцесинг, розбір формальних записів і виклик UDPipe. Решту модулів описано в розділі «Що ще не зроблено».

## Відповідність ТЗ

| Модуль за ТЗ | Пакет | Стан |
|---|---|---|
| Препроцесинг тексту | `geosolver/preprocessing` | є |
| Аналіз тексту із застосуванням UDPipe | `geosolver/analysis/formal`, `geosolver/analysis/udpipe` | розбір формальних записів і виклик UDPipe є; шаблони над деревом залежностей ще ні |
| Фрагмент онтології планіметрії | `geosolver/ontology` | ще ні |
| Аналіз того, що потрібно знайти | окремий пакет | ще ні |

## Потік даних

```
сирий текст
  │  preprocessing: 7 кроків (нормалізація, назви точок → плейсхолдери, одиниці)
  ▼
текст + таблиця назв (EntityTable)
  │  analysis.formal: записи AB = BC, ∠A + ∠C = 70° → рівності; у тексті лишається маркер REC1
  ▼
текст без записів + рівності
  │  analysis.udpipe: CoNLL-U розмітка решти речень
  ▼
ProblemState
```

## Контракт між кроками

Кроки не імпортують один одного. Усе, що вони знають, це `ProblemState` (`geosolver/model/state.py`):

| Поле | Зміст |
|---|---|
| `raw_text` | текст умови без змін |
| `text` | поточний текст (змінюється кроками) |
| `entities` | `EntityTable`: плейсхолдер → назва, а також формат плейсхолдера |
| `equations` | маркер запису → `Equation` |
| `conllu` | розмітка UDPipe |

Крок наслідує `PipelineStep` і оголошує `name`, `requires` (поля, які він читає) та `provides` (поля, які він
змінює). `apply(state)` повертає новий стан, старий не змінюється (`dataclass(frozen=True)`).

`Pipeline` перевіряє контракт двічі:
1. **Під час створення:** кожне поле з `requires` має дати один з попередніх кроків; `provides` не може містити
   поле, якого немає в `ProblemState`.
2. **Під час запуску:** крок не може змінити поле, якого немає в його `provides`.

Порядок кроків лежить в одному файлі, `geosolver/pipeline/resources/pipelines.json`. Назва, що починається
з `@`, підключає інший конвеєр. Зараз описано: `preprocessing`, `analysis` і `udpipe_only`.

## Кроки

| Крок | Пакет | requires | provides |
|---|---|---|---|
| `normalize_characters` | preprocessing | text | text |
| `remove_service_phrases` | preprocessing | text | text |
| `replace_triangle_signs` | preprocessing | text | text |
| `fix_homoglyphs` | preprocessing | text | text |
| `extract_entities` | preprocessing | text | text, entities |
| `normalize_units` | preprocessing | text | text |
| `fix_spacing` | preprocessing | text | text |
| `extract_formal_records` | analysis.formal | text, entities | text, equations |
| `parse_udpipe` | analysis.udpipe | text | conllu |

## Пакети і дозволені залежності

| Пакет | Може імпортувати |
|---|---|
| `model` | нічого |
| `pipeline` | `model` |
| `preprocessing`, `analysis.formal`, `analysis.udpipe`, `bank` | `model`, `pipeline` |
| `application` | усі пакети |

`geosolver/errors.py` доступний усім. `application/factory.py` є єдиним місцем, яке знає всі конкретні класи й
складає конвеєри. Правила в таблиці перевіряє `tests/test_architecture.py`.

## Дані окремо від алгоритму

| Що | Де лежить | Хто виконує |
|---|---|---|
| Правила нормалізації, службові фрази, кирилиця → латиниця, формат плейсхолдера | `preprocessing/resources/uk.json` | класи кроків препроцесора |
| Таблиця токенів і граматика формальних записів | `analysis/formal/resources/record_language.json` | `Lexer` і `GrammarTableBuilder` |
| Слова, одиниці, довжини назв, формат маркера | `analysis/formal/resources/vocabulary_uk.json` | `Vocabulary` |
| Порядок кроків | `pipeline/resources/pipelines.json` | `ApplicationFactory` |

Граматика формальних записів подається як дані. `GrammarTableBuilder` будує за нею таблицю LALR(1) і відхиляє
дефектну граматику (невизначений символ, неоднозначність, відсутня семантична дія). `TableParser` розбирає
за таблицею і про конкретну граматику нічого не знає. Тест `test_engine.py` розбирає на тому самому
білдері зовсім іншу граматику (калькулятор). Семантичні дії (`RecordActions`) це код, граматика посилається
на них за назвою.

## Як розширювати

| Завдання | Що змінити |
|---|---|
| Новий крок | клас, який наслідує `PipelineStep`, рядок у `ApplicationFactory._step` і назва в `pipelines.json` |
| Нова одиниця виміру | запис у `vocabulary_uk.json` (`units`) |
| Нова форма запису (наприклад, відношення) | правило в `record_language.json` і семантична дія в `RecordActions` |
| Інша мова умов | нові `uk.json` і `vocabulary_*.json`, код не змінюється |
| Інше джерело розмітки замість UDPipe | клас, який наслідує `ConlluSource` |

## Що ще не зроблено

- Шаблони над деревом залежностей UDPipe: з речень видобуваються значення величин і шукане.
- Модуль «що знайти».
- Онтологія: клас трикутника, відрізки, формули як дані, розв'язувач, перевірка узгодженості.
- Загальний запуск «умова → відповідь» (зараз `python -m geosolver "умова"` показує результат аналізу).

## Тести і правила стилю

`python -m pytest -q`. Тести використовують заглушку `FakeConlluSource` замість UDPipe, тож мережа не потрібна.
`tests/test_architecture.py` перевіряє: у пакеті немає вільних функцій, метод не довший за 20 рядків,
клас не довший за 150, пакети імпортують лише дозволене.

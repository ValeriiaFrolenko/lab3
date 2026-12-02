# Архітектура geosolver

Цей документ відповідає на питання, яких немає в `README.md`: **який файл коли викликається, ким і для чого**. README описує, *що* система вміє. Тут описано, *як* вона влаштована і в якому порядку працює код.

Усе нижче перевірено за кодом: порядок кроків, порядок правил і стадій, ланцюжок джерел UDPipe, помилки. Діаграми — Mermaid, GitHub рендерить їх автоматично.

## Зміст

1. [Одна картинка](#1-одна-картинка)
2. [Три ідеї, на яких усе тримається](#2-три-ідеї-на-яких-усе-тримається)
3. [Точки входу: що запускає користувач](#3-точки-входу-що-запускає-користувач)
4. [Два періоди життя: збірка і виконання](#4-два-періоди-життя-збірка-і-виконання)
5. [Конвеєри з `pipelines.json`](#5-конвеєри-з-pipelinesjson)
6. [Наскрізний приклад: одна задача крок за кроком](#6-наскрізний-приклад-одна-задача-крок-за-кроком)
7. [Довідник по пакетах і файлах](#7-довідник-по-пакетах-і-файлах)
8. [Звідки береться розмітка UDPipe](#8-звідки-береться-розмітка-udpipe)
9. [Розв'язувач зсередини](#9-розвязувач-зсередини)
10. [Помилки: відмова чи збій](#10-помилки-відмова-чи-збій)
11. [Файли даних](#11-файли-даних)
12. [Заборонені залежності між пакетами](#12-заборонені-залежності-між-пакетами)
13. [Тести: що що перевіряє](#13-тести-що-що-перевіряє)
14. [Хочу змінити X: куди йти](#14-хочу-змінити-x-куди-йти)

---

## 1. Одна картинка

```mermaid
flowchart TB
    subgraph ENTRY["Точки входу"]
        E1["python -m geosolver 'текст'<br/>geosolver/__main__.py"]
        E2["python -m scripts.run_control<br/>scripts/run_control.py"]
        E3["python -m scripts.run_bank<br/>scripts/run_bank.py"]
        E4["pytest"]
    end

    subgraph CLI["application/ — командні рядки"]
        C1["AnalysisCli"]
        C2["ControlCli"]
        C3["BankCli"]
    end

    FACTORY["ApplicationFactory<br/>application/factory.py<br/>єдине місце, що знає всі класи"]
    JSON[("pipeline/resources/<br/>pipelines.json<br/>списки кроків")]
    PIPE["Pipeline.run(текст)<br/>pipeline/pipeline.py"]

    subgraph STEPS["12 кроків — кожен читає й повертає ProblemState"]
        direction TB
        S1["1-7. Препроцесинг<br/>preprocessing/"]
        S2["8. extract_formal_records<br/>analysis/formal/"]
        S3["9. parse_udpipe<br/>analysis/udpipe/"]
        S4["10. extract_facts<br/>analysis/extraction/"]
        S5["11. bind_elements<br/>binding/"]
        S6["12. solve_problem<br/>solving/"]
        S1 --> S2 --> S3 --> S4 --> S5 --> S6
    end

    ONTO[("ontology/<br/>taxonomy.json")]
    NET["Сервіс UDPipe 2<br/>LINDAT, мережа"]
    SNAP[("data/udpipe_snapshot/<br/>закомічена розмітка")]
    BANK[("bank/tasks.xlsx<br/>208 задач")]

    E1 --> C1
    E2 --> C2
    E3 --> C3
    C1 --> FACTORY
    C2 --> FACTORY
    C3 --> FACTORY
    FACTORY -- "читає" --> JSON
    FACTORY -- "створює" --> PIPE
    PIPE -- "виконує по черзі" --> STEPS
    S4 -. "схема елементів" .-> ONTO
    S5 -. "перевірки" .-> ONTO
    S6 -. "формули" .-> ONTO
    S3 -- "спершу снапшот" --> SNAP
    S3 -. "лише якщо немає" .-> NET
    C2 -- "читає" --> BANK
    C3 -- "читає" --> BANK
    E4 -. "тести ходять у ті самі класи" .-> FACTORY
```

Коротко: користувач запускає командний рядок → той просить у фабрики конвеєр → конвеєр проганяє текст через 12 кроків → на виході число.

---

## 2. Три ідеї, на яких усе тримається

**1. Один незмінний об'єкт `ProblemState` проходить через усі кроки.**
Файл `model/state.py`. Це `frozen dataclass` із сімома полями:

| Поле | Хто заповнює | Що там |
|---|---|---|
| `raw_text` | `ProblemState.start()` | вхідний текст, не змінюється ніколи |
| `text` | препроцесинг, `extract_formal_records` | поточна версія тексту |
| `entities` | `extract_entities` | таблиця `ENT1 → ABC`, `ENT2 → A`… |
| `equations` | `extract_formal_records` | таблиця `REC1 → рівняння` |
| `conllu` | `parse_udpipe` | розмітка UDPipe (текст у форматі CoNLL-U) |
| `problem` | `extract_facts`, потім `bind_elements` | елементи, факти, запит |
| `answer` | `solve_problem` | число й одиниця |

Крок не змінює стан, а повертає новий (`state.with_values(...)`). Повна таблиця кроків з їхніми `requires` і `provides` — у розділі 5.

**2. Кожен крок оголошує контракт: `requires` і `provides`.**
Файл `pipeline/step.py` (базовий клас) і `pipeline/pipeline.py` (виконавець). Перевірка двічі:
- під час збірки конвеєра: чи кожне поле з `requires` уже дав хтось раніше. Якщо кроки переставили неправильно, `PipelineError` вилітає ще до першої задачі;
- під час виконання: після кожного кроку порівнюються поля до і після. Якщо крок змінив поле, якого немає в його `provides`, знову `PipelineError`.

Кроки не знають один про одного. Саме це дозволяє переставляти їх у `pipelines.json`.

**3. Усе, що залежить від мови чи геометрії, лежить у файлах даних, а не в коді.**
Слова, шаблони, граматика, формули, одиниці, список конвеєрів: JSON і `.lark` (розділ 11). У коді лишається лише алгоритм. Тому в розділі 14 («Хочу змінити X») для більшості змін названо файл даних, а не клас.

---

## 3. Точки входу: що запускає користувач

| Команда | Файл | Клас | Конвеєр | Що робить і куди пише |
|---|---|---|---|---|
| `python -m geosolver "текст"` | `geosolver/__main__.py` | `AnalysisCli` | `solve` | Розв'язує **одну** задачу. Друкує текст після препроцесингу, сутності, рівняння, елементи, факти, запит, відповідь |
| `python -m scripts.run_control [--bank …] [--all]` | `scripts/run_control.py` | `ControlCli` | `solve` | Розв'язує **весь банк**, порівнює з очікуваним, друкує звіт і пише `data/reports/<банк>.txt` |
| `python -m scripts.run_bank` | `scripts/run_bank.py` | `BankCli` | `udpipe_only` | Проганяє банк лише через UDPipe, зберігає розмітку у `data/conllu/` |
| `python -m scripts.run_bank --preprocess` | те саме | `BankCli` | `analysis` | Те саме, але після препроцесингу; зберігає в `data/conllu_preprocessed/` |
| `python -m scripts.run_bank --snapshot` | те саме | `BankCli` | `analysis` | Те саме, і додатково кладе розмітку в `data/udpipe_snapshot/` |
| `python -m scripts.compare_triangle_sign` | `scripts/compare_triangle_sign.py` | `TriangleSignComparison` | `analysis` (із заглушкою замість UDPipe) | Одноразовий дослідницький скрипт: порівнює розмітку трьох способів запису знака △, пише `tests/preprocessing/triangle_sign_parses.txt`. У основний потік не входить |
| `pytest` | `tests/` | — | усі | Розділ 13 |

`scripts/*.py` — тонкі обгортки по 5 рядків: `sys.exit(Клас().run(sys.argv[1:]))`. Уся логіка в `geosolver/application/`.

Допоміжні класи банку (`geosolver/bank/`), які викликають командні рядки:

| Файл | Клас | Хто викликає | Для чого |
|---|---|---|---|
| `bank/reader.py` | `BankReader`, `BankTask` | `ControlCli`, `BankCli` | Читає `.xlsx`, знаходить колонки за заголовками (`bank/resources/columns.json`), повертає список задач |
| `bank/control.py` | `ControlEvaluator`, `ControlResult` | `ControlCli` | Проганяє кожну задачу через конвеєр і ставить вердикт: `correct`, `refused`, `wrong`, `crashed` (розділ 10) |
| `bank/runner.py` | `BankRunner` | `BankCli` | Проганяє задачі й зберігає розмітку по файлу на задачу плюс `all.txt` |

---

## 4. Два періоди життя: збірка і виконання

Це найчастіше джерело плутанини, бо клас «викликається» в двох різних моментах.

```mermaid
sequenceDiagram
    autonumber
    actor U as Користувач
    participant CLI as AnalysisCli
    participant F as ApplicationFactory
    participant P as Pipeline
    participant S as Кроки (12 штук)

    U->>CLI: python -m geosolver "текст"
    rect rgb(235, 245, 255)
    Note over CLI,P: ЗБІРКА (один раз на запуск)
    CLI->>F: create_pipeline("solve")
    F->>F: прочитати pipelines.json,<br/>розгорнути @-посилання у 12 назв
    F->>F: Rules.load, Ontology.load,<br/>Vocabulary.load, Lexicon.load,<br/>граматика .lark — читаються з диска
    F->>S: створити 12 об'єктів кроків
    F->>P: Pipeline(кроки)
    P->>P: перевірити requires/provides
    end
    rect rgb(240, 255, 240)
    Note over CLI,S: ВИКОНАННЯ (на кожну задачу)
    CLI->>P: run(текст)
    loop 12 разів
        P->>S: step.apply(state)
        S-->>P: новий state
        P->>P: перевірити, що змінено лише provides
    end
    P-->>CLI: фінальний state
    end
    CLI-->>U: відповідь або "ІмʼяПомилки: причина"
```

Що з цього випливає:
- Файли даних (JSON, `.lark`) читаються **один раз при збірці**, а не на кожну задачу.
- Виняток: розбирач формальних записів. Шаблон назв точок стає відомий лише під час виконання, тому `ExtractFormalRecords` будує розбирач **на першій задачі** з таким шаблоном і далі тримає в кеші (`_extractors`).
- `ApplicationFactory` викликає `Ontology.load()` один раз (`cached_property`) і віддає одну онтологію трьом крокам: `extract_facts`, `bind_elements`, `solve_problem`.

---

## 5. Конвеєри з `pipelines.json`

Файл `geosolver/pipeline/resources/pipelines.json`. Запис вигляду `@назва` означає «вставити сюди інший конвеєр».

| Конвеєр | Склад | Хто використовує |
|---|---|---|
| `preprocessing` | 7 кроків препроцесингу | лише як частина інших |
| `analysis` | `@preprocessing` + `extract_formal_records` + `parse_udpipe` | `BankCli --preprocess/--snapshot`, `compare_triangle_sign.py` |
| `extraction` | `@analysis` + `extract_facts` + `bind_elements` | лише як частина `solve` |
| `solve` | `@extraction` + `solve_problem` | `AnalysisCli`, `ControlCli`, тести |
| `udpipe_only` | `parse_udpipe` | `BankCli` без прапорців |

Повний порядок 12 кроків конвеєра `solve` (порядок перевірений у `Pipeline._check_dependencies`):

| № | Крок (`name`) | Клас | Файл | `requires` | `provides` |
|---|---|---|---|---|---|
| 1 | `normalize_characters` | `NormalizeCharacters` | `preprocessing/steps.py` | text | text |
| 2 | `replace_triangle_signs` | `ReplaceTriangleSigns` | `preprocessing/steps.py` | text | text |
| 3 | `remove_service_phrases` | `RemoveServicePhrases` | `preprocessing/steps.py` | text | text |
| 4 | `fix_homoglyphs` | `FixHomoglyphs` | `preprocessing/steps.py` | text | text |
| 5 | `extract_entities` | `ExtractEntities` | `preprocessing/steps.py` | text | text, **entities** |
| 6 | `normalize_units` | `NormalizeUnits` | `preprocessing/steps.py` | text | text |
| 7 | `fix_spacing` | `FixSpacing` | `preprocessing/steps.py` | text | text |
| 8 | `extract_formal_records` | `ExtractFormalRecords` | `analysis/formal/step.py` | text, entities | text, **equations** |
| 9 | `parse_udpipe` | `ParseWithUDPipe` | `analysis/udpipe/step.py` | text | **conllu** |
| 10 | `extract_facts` | `ExtractFacts` | `analysis/extraction/step.py` | conllu, entities, equations | **problem** |
| 11 | `bind_elements` | `BindElements` | `binding/step.py` | problem | problem |
| 12 | `solve_problem` | `SolveProblem` | `solving/step.py` | problem | **answer** |

Файл `*/step.py` у кожному пакеті — це тонка обгортка: прочитати поля зі стану, викликати «справжній» клас пакета, записати результат назад. Уся робота в сусідніх файлах.

---

## 6. Наскрізний приклад: одна задача крок за кроком

Задача: `У трикутнику ABC ∠A = 50°, ∠B = 60°. Знайдіть ∠C.`
Нижче реальний стан після кожного кроку (знято запуском конвеєра).

| Після кроку | Що змінилося в `ProblemState` |
|---|---|
| 1-4 (нормалізація, знак △, службові фрази, гомогліфи) | `text` без змін: тут нічого виправляти |
| 5 `extract_entities` | `text` = `У трикутнику ENT1 ∠ENT2 = 50°, ∠ENT3 = 60°. Знайдіть ∠ENT4.`<br/>`entities` = `{ENT1: ABC, ENT2: A, ENT3: B, ENT4: C}` |
| 6 `normalize_units` | `°` → слово: `∠ENT2 = 50 градусів` |
| 7 `fix_spacing` | без змін |
| 8 `extract_formal_records` | `text` = `У трикутнику ENT1 REC1, REC2. Знайдіть ∠ENT4.`<br/>`equations` = `{REC1: ∠A = 50°, REC2: ∠B = 60°}` (вже як об'єкти `Equation`) |
| 9 `parse_udpipe` | `conllu` = 22 рядки розмітки (частини мови, залежності між словами) |
| 10 `extract_facts` | `problem`: елементи `T` (трикутник ABC) і `query:C` (кут); факти: два `EquationFact`; запит: градусна міра `query:C` |
| 11 `bind_elements` | З'явилися елементи `angle:A` і `angle:B`; у фактах «`Reference` кут A» замінено на «`Magnitude` елемента `angle:A`» |
| 12 `solve_problem` | `answer` = `70.0 deg` |

Чому так: речення «Знайдіть ∠C» UDPipe розбирає як звичайну прозу, а `∠A = 50°` — ні, бо це не мова. Тому записи спершу вирізають (крок 8) і лишають маркери `REC1`, `REC2`, щоб UDPipe мав граматично цілі речення. Далі крок 10 збирає запит із прози, а рівняння бере готовими з `equations`. Крок 11 ототожнює назви з рівнянь (`A`, `B`) з елементами. Крок 12 знаходить `C` з формули `A + B + C = 180` (рядок у `ontology/resources/taxonomy.json`).

Щоб побачити це самому: `python -m geosolver "…"` друкує проміжні дані.

---

## 7. Довідник по пакетах і файлах

Скрізь: **коли** = у який момент викликається, **ким** = який клас/файл створює або викликає.

### 7.1. `model/` — спільні структури даних (без логіки)

Від цього пакета залежать усі, а він не залежить ні від кого. Тут лише `dataclass`-и.

| Файл | Що містить | Хто користується |
|---|---|---|
| `state.py` | `ProblemState` | усі кроки, `Pipeline`, `BankRunner` |
| `entities.py` | `EntityTable`: `ENT1 → ABC` | препроцесинг створює; формальні записи й видобування читають |
| `elements.py` | `Element` (вид, назва, роль), `Pointer` («ця сторона»), `Magnitude` (довжина, міра кута) | видобування створює; зв'язування й розв'язувач читають |
| `facts.py` | `Quantity` (число+одиниця), `Sum`, `Product`, `Quotient`, `Ratio`, `Root`, `Negated`, `Reference`, `Equation` | формальні записи створюють; видобування, зв'язування, розв'язувач читають |
| `statements.py` | Факти: `TriangleClass`, `ValueFact`, `EquationFact`, `GroupRatio`, `Relation`, `Construction`, `Query`; сам `Problem` | видобування створює; зв'язування перебудовує; розв'язувач читає |
| `answer.py` | `Answer` (значення, одиниця) | розв'язувач створює; `ControlEvaluator` порівнює |

### 7.2. `pipeline/` — каркас конвеєра

| Файл | Що робить | Коли |
|---|---|---|
| `step.py` | Абстрактний `PipelineStep` з `requires`, `provides`, `apply()` | при визначенні кроків |
| `pipeline.py` | `Pipeline`: перевіряє контракти й виконує кроки | збірка: перевірка залежностей; виконання: `run()` |
| `resources/pipelines.json` | Списки кроків | читає фабрика при збірці |

### 7.3. `preprocessing/` — кроки 1-7

Готують текст до розбору. Усе мовне береться з `preprocessing/resources/uk.json` через `Rules`.

| Файл | Що робить | Коли |
|---|---|---|
| `steps.py` | Сім класів кроків (таблиця в розділі 5) | виконання, кроки 1-7 |
| `rules.py` | `Rules.load()` читає `uk.json`: таблиця символів, службові фрази, форми слова «трикутник», гомогліфи, одиниці | збірка |
| `entity_registry.py` | `EntityRegistry`: видає плейсхолдери, одна й та сама назва завжди дає один `ENTn` | виконання, крок 5 (`ExtractEntities`) |
| `resources/uk.json` | Дані | — |

### 7.4. `analysis/formal/` — крок 8: формальні записи (`AB = BC`, `∠A + ∠C = 70°`)

Окремий аналізатор на бібліотеці Lark. Мета: вирізати записи з тексту, перш ніж він потрапить до UDPipe.

Порядок усередині кроку 8 (`FormalRecordExtractor.extract`):

```mermaid
flowchart LR
    T["text з ENT-плейсхолдерами"] --> L["RecordLocator<br/>engine/locator.py<br/>знайти межі записів"]
    L --> LX["LexicalTable<br/>engine/lexicon.py<br/>розбити на токени й прозу"]
    L --> PR["RecordParser<br/>engine/parser.py<br/>Lark LALR 1"]
    PR --> AC["RecordActions<br/>actions.py<br/>дерево розбору → Equation"]
    AC --> SA["SemanticAnalyzer<br/>semantics.py<br/>перевірити зміст і назви"]
    SA --> MK["MarkerMasker<br/>masker.py<br/>записи → REC1, REC2"]
    MK --> OUT["state.text + state.equations"]
```

| Файл | Що робить | Коли |
|---|---|---|
| `step.py` | `ExtractFormalRecords`: крок конвеєра, кешує вилучник на шаблон назв | виконання |
| `extractor.py` | `FormalRecordExtractor` (складає три частини), `FormalExtractorBuilder` (будує їх), `FormalResult` | збірка → будівник; виконання → `extract()` |
| `language.py` | `RecordLanguage.load()` читає `records_uk.lark` + `record_lexicon_uk.json` | збірка |
| `vocabulary.py` | `Vocabulary.load()` читає `vocabulary_uk.json`: одиниці, довжини назв, зарезервовані символи, формат маркера | збірка |
| `actions.py` | `RecordActions`: по методу на правило граматики, будує `Sum`, `Ratio`, `Quantity`… | виконання, під час розбору |
| `semantics.py` | `SemanticAnalyzer.resolve()`: замінює `ENTn` на назви, перевіряє, що назва може позначати те, що каже запис | виконання |
| `masker.py` | `MarkerMasker`: замінює записи маркерами | виконання |
| `engine/lexicon.py` | `LexicalTable`: ділить текст на токени запису й прозу | виконання |
| `engine/locator.py` | `RecordLocator`: знаходить, де починається й закінчується кожен запис | виконання |
| `engine/parser.py` | `RecordParser`: обгортка над Lark | виконання |
| `resources/records_uk.lark` | Граматика записів | — |
| `resources/record_lexicon_uk.json` | Таблиця токенів | — |
| `resources/vocabulary_uk.json` | Словник записів | — |

`engine/` не знає жодної мови: він отримує граматику й токени ззовні. Тест `test_architecture.py` забороняє йому імпортувати будь-що інше.

### 7.5. `analysis/udpipe/` — крок 9: розмітка

Крок надсилає `state.text` у UDPipe і кладе відповідь у `state.conllu`. Саме джерело відповіді змінне.

| Файл | Що робить | Коли |
|---|---|---|
| `step.py` | `ParseWithUDPipe`: `state.conllu = source.conllu(state.text)` | виконання |
| `source.py` | Абстрактний `ConlluSource`: `identity` (назва моделі) + `conllu(text)` | інтерфейс |
| `rest_source.py` | `RestUDPipeSource`: HTTP-запит до сервісу LINDAT | лише якщо розмітки немає ні у снапшоті, ні в кеші |
| `cached_source.py` | `CachedConlluSource`: обгортка, що кладе відповіді на диск | завжди, поверх REST |
| `snapshot_source.py` | `SnapshotConlluSource`: читає закомічені файли, інакше питає інше джерело | завжди, зовнішній шар |
| `file_store.py` | `ConlluFileStore`: файл `<модель>__<sha256[:16]>.conllu` | викликають обидва джерела вище |
| `settings.py` | `UDPipeSettings.load()` читає `resources/udpipe.json` (адреса і модель) | збірка |

Розділ 8 показує, як ці джерела вкладені одне в одне.

### 7.6. `analysis/extraction/` — крок 10: з дерева залежностей у факти

Серце системи. Бере розмітку UDPipe й за граматичними правилами збирає `Problem`.

Порядок усередині `FactExtractor.extract` (файл `extractor.py`):

1. `ConlluReader.read(conllu)` перетворює текст CoNLL-U на список речень (`Sentence`) із токенами (`conllu.py`);
2. для кожного речення `MentionFinder.find` шукає іменники, які словник знає як елементи трикутника (`mentions.py`);
3. створюється порожня чернетка `ProblemDraft` (`draft.py`), яка запам'ятовує, які токени вже «зрозумілі»;
4. **кожне правило по черзі проходить по всіх реченнях** і дописує в чернетку (порядок нижче);
5. `CoverageCheck` перевіряє, що жодне слово не лишилось незрозумілим (`coverage.py`); інакше `ExtractionError` з переліком слів;
6. запит має бути рівно один, інакше `ExtractionError`;
7. з чернетки й `equations` збирається `Problem`.

Порядок правил (з `builder.py`; порядок важливий: раніше стоїть той, що «забирає» токени):

| № | Правило | Файл | Приклад конструкції |
|---|---|---|---|
| 1 | `MidlinesRule` | `rules/figure.py` | «трикутник, сторонами якого є середні лінії» |
| 2 | `TriangleRule` | `rules/figure.py` | «трикутник PQR рівносторонній» |
| 3 | `AnglePlaceRule` | `rules/figure.py` | «кут при основі» |
| 4 | `PartitiveRule` | `rules/figure.py` | «один з катетів» |
| 5 | `DivideRule` | `rules/relations.py` | «бісектриса ділить сторону» |
| 6 | `DrawnToRule` | `rules/relations.py` | «висота до основи» |
| 7 | `BisectsRule` | `rules/relations.py` | «бісектриса кута B» |
| 8 | `AngleLinkRule` | `rules/relations.py` | «кут між ними» |
| 9 | `MidpointRule` | `rules/relations.py` | «M і N — середини сторін» |
| 10 | `OppositeRule` | `rules/relations.py` | «сторона, що лежить проти кута» |
| 11 | `RatioRule` | `rules/numbers.py` | «сторони відносяться як 2 : 3 : 4» |
| 12 | `ValueRule` | `rules/values.py` | числа з одиницями → значення елементів |
| 13 | `ParallelRule` | `rules/relations.py` | «середня лінія, паралельна стороні» |
| 14 | `QueryRule` | `rules/query.py` | що шукати («Знайдіть…», «Чому дорівнює…») |
| 15 | `NamedElementRule` | `rules/figure.py` | «BK — бісектриса» |

Допоміжні файли (самі правилами не є, їх викликають правила):

| Файл | Хто викликає | Для чого |
|---|---|---|
| `rules/base.py` | усі правила | Базовий клас `ExtractionRule` із `apply(sentence, mentions, draft)` |
| `rules/each.py` | `ValueRule` | «по 13 см», «13, 14 і 15 см»: одне значення на кілька елементів |
| `quantities.py` | `ValueRule` | Знаходить «число + одиниця» і групує їх |
| `referents.py` | `ValueRule`, `QueryRule` | Визначає, до чого насправді відсилає слово |
| `lexicon.py` | `MentionFinder`, `ProblemDraft`, `QuantityGroups` | Словник слів умови; читає `resources/lexicon_uk.json` |
| `builder.py` | фабрика | Створює `Lexicon`, збирає 15 правил у правильному порядку |
| `step.py` | `Pipeline` | Крок: `state.problem = extractor.extract(conllu, entities, equations)` |

Головне правило цього пакета: **слово, якого не зрозуміли, не ігнорується**. Система відхиляє задачу, а не вгадує.

### 7.7. `ontology/` — знання про планіметрію

Один файл даних `resources/taxonomy.json`, прочитаний у шість об'єктів. Складає їх `Ontology.load()` (`ontology.py`).

| Файл | Об'єкт | Що знає | Хто користується |
|---|---|---|---|
| `ontology.py` | `Ontology` | Склеює все нижче; `ontology.classes`, `.schema`, `.formulas`, `.variables`, `.units` | фабрика → видобування, зв'язування, розв'язувач |
| `hierarchy.py` | `ClassHierarchy` | Класи: `triangle → isosceles → equilateral`, `right`; несумісні пари | `Theory`, `ConsistencyCheck` |
| `schema.py` | `ElementSchema` | Види елементів, ролі, відношення, уточнювачі, допустимі величини | видобування, зв'язування, розв'язувач |
| `formulas.py` | `FormulaBook` | Формули як рівняння й теореми-наслідки (`a = b ⇒ A = B`) | `Theory` |
| `variables.py` | `VariableSchema` | Імена змінних у формулах (`a`, `h_c`, `S`…) | `Ontology` |
| `slots.py` | `Slots` | Позиції в стандартному трикутнику, перейменування вершин | розв'язувач |
| `units.py` | `Units` | Одиниці й множники (`см`, `см²`, `°`) | розв'язувач |

### 7.8. `binding/` — крок 11: «як написано» → «як розв'язувати»

`BindElements` (`step.py`) викликає `Binder.bind()` (`binder.py`), який проганяє задачу через 9 стадій **у фіксованому порядку**. Кожна стадія повертає нову `Problem`.

| № | Стадія | Файл | Що робить |
|---|---|---|---|
| 1 | `MainTriangle` | `binder.py` | Гарантує, що елемент «головний трикутник» існує |
| 2 | `VocabularyCheck` | `checks.py` | Усе, що сказав текст, мусить бути в таксономії |
| 3 | `ElementMerger` | `merger.py` | `AB` і `BA`, «гіпотенуза» в однині → один елемент |
| 4 | `SizeIdentifier` | `identifier.py` | «Сторона 17 см» ототожнюється з раніше названою |
| 5 | `PointerResolver` | `pointers.py` | «Ця сторона», «вони» → конкретні елементи |
| 6 | `PartsBuilder` | `parts.py` | Бісектриса ділить сторону → дві частини |
| 7 | `SelectorResolver` | `selectors.py` | «Менший», «найбільший» → конкретний елемент або відношення min/max |
| 8 | `EquationTranslator` | `equations.py` | Назви в рівняннях (`A`, `AB`) → виміри елементів |
| 9 | `ConsistencyCheck` | `checks.py` | Фінальна перевірка на суперечності |

Допоміжні файли:

| Файл | Хто викликає | Для чого |
|---|---|---|
| `stage.py` | усі стадії | Базовий клас `BindingStage` |
| `names.py` | `ElementMerger`, `EquationTranslator`, `ElementScope` | `NameKeys`: ключі, за якими `AB` = `BA`, а `B` усередині `ABC` — вершина |
| `scope.py` | `EquationTranslator` | `ElementScope`: знайти елемент за назвою з рівняння |
| `numbers.py` | `SelectorResolver` | `ComparableNumbers`: розміри, за якими можна порівняти елементи |

Усе, що не визначається без здогаду, дає `BindingError`.

### 7.9. `solving/` — крок 12

Не знає слів умови. Бачить лише зв'язану `Problem`. Докладно в розділі 9.

| Файл | Клас | Роль |
|---|---|---|
| `step.py` | `SolveProblem` | Крок: `state.answer = solver.solve(state.problem)` |
| `solver.py` | `Solver` | Диригент: перебирає читання, збирає відповідь |
| `theory.py` | `Theory` | Формули онтології для трикутників задачі як рівняння |
| `search.py` | `LayoutSearch` | Знаходить усі читання задачі |
| `stages.py` | 6 класів `…Stage` | Етапи розставлення елементів у стандартному трикутнику |
| `layout.py` | `Layout` | Одне читання: де що лежить |
| `constraints.py` | `LayoutConstraints` | Відкидає читання, що суперечать умові незалежно від чисел |
| `translator.py` | `FactTranslator` | Факти задачі → рівняння для одного читання |
| `resolver.py` | `ElementResolver` | Елемент → змінна (`T.m_c`) |
| `symbols.py` | `Symbols`, `ExpressionParser` | Створює змінні, читає формули з таксономії |
| `names.py` | `NameResolver` | Назва сторони/кута → позиція |
| `index.py` | `ProblemIndex` | Швидкі запити до відношень задачі |
| `equation.py` | `Equation`, `Numbers` | Рівняння + числові перевірки |
| `linear.py` | `LinearSystem` | Метод Гаусса |
| `propagator.py` | `Propagator`, `LinearStep`, `JointStep` | Виводить наслідки з рівнянь, доки з'являється нове |
| `units.py` | `UnitReference` | Одиниця відповіді |

### 7.10. `application/` — склейка

| Файл | Роль |
|---|---|
| `factory.py` | `ApplicationFactory`: єдиний файл, який імпортує конкретні кроки. Читає `pipelines.json`, створює кроки, вирішує, звідки брати UDPipe |
| `analysis_cli.py` | `AnalysisCli` (одна задача) |
| `control_cli.py` | `ControlCli` (оцінка банку) |
| `bank_cli.py` | `BankCli` (наповнення снапшоту) |

### 7.11. `errors.py`

Ієрархія помилок. Розділ 10.

---

## 8. Звідки береться розмітка UDPipe

Мережа потрібна лише для нових текстів. Джерела вкладені «матрьошкою»; спершу перевіряється найзовнішнє.

**За замовчуванням** (`ApplicationFactory._source`, користується `AnalysisCli` і тести без підробки):

```mermaid
flowchart LR
    Q["ParseWithUDPipe<br/>питає розмітку для тексту"] --> SN{"SnapshotConlluSource<br/>є файл у<br/>data/udpipe_snapshot/ ?"}
    SN -- "так" --> OUT["повернути розмітку"]
    SN -- "ні" --> CA{"CachedConlluSource<br/>є файл у<br/>data/cache/ ?"}
    CA -- "так" --> OUT
    CA -- "ні" --> RE["RestUDPipeSource<br/>HTTP до LINDAT"]
    RE --> W["записати в data/cache/"]
    W --> OUT
```

**Для `ControlCli` і `BankCli --snapshot`** (`ApplicationFactory.create_snapshot_writer`):

```mermaid
flowchart LR
    Q["ParseWithUDPipe"] --> CA{"CachedConlluSource<br/>каталог = data/udpipe_snapshot/<br/>є файл ?"}
    CA -- "так" --> OUT["повернути розмітку"]
    CA -- "ні" --> RE["RestUDPipeSource"]
    RE --> W["записати в data/udpipe_snapshot/"]
    W --> OUT
```

Різниця: у другому варіанті нові відповіді потрапляють у закомічений снапшот, у першому лише в локальний кеш `data/cache/` (він у `.gitignore`).

Ключ файлу: `<назва моделі>__<перші 16 символів sha256 тексту після препроцесингу>.conllu`. Тому той самий текст у різних задачах дає один файл, а нова модель UDPipe не змішується зі старою.

---

## 9. Розв'язувач зсередини

Вхід: зв'язана `Problem`. Вихід: `Answer`. Диригент: `Solver.solve()` (`solving/solver.py`).

**Ідея.** Назва «сторона AB» не каже, яка саме з трьох сторін стандартного трикутника це. Тому розв'язувач перебирає всі розумні **читання** (розташування елементів), для кожного розв'язує систему рівнянь, а потім звіряє результати.

```mermaid
flowchart TB
    P["Problem"] --> TH["Theory<br/>theory.py<br/>формули класів трикутників<br/>→ рівняння"]
    P --> UR["UnitReference<br/>units.py<br/>в яких одиницях відповідь"]
    P --> LS["LayoutSearch<br/>search.py"]

    subgraph STG["Етапи розставлення в LayoutSearch, по черзі"]
        direction LR
        G1["LetterStage<br/>літери назви → вершини"] --> G2["NamedStage<br/>названі сторони й кути"] --> G3["FreeStage side<br/>сторони без назви"] --> G4["FreeStage angle<br/>кути без назви"] --> G5["CevianStage<br/>до якої сторони проведено"] --> G6["PartStage<br/>частини сторони"] --> G7["ExtremumStage<br/>менша з двох частин"]
    end

    LS --> STG
    STG --> CON["LayoutConstraints<br/>constraints.py<br/>після кожного етапу<br/>відкидає неможливі читання"]
    CON --> LAY["список Layout<br/>по одному на клас еквівалентних"]

    LAY --> LOOP{"для кожного читання"}
    LOOP --> FT["FactTranslator<br/>translator.py<br/>факти → рівняння"]
    FT --> PROP["Propagator<br/>propagator.py<br/>LinearStep, JointStep<br/>виводить усе, що можна"]
    TH --> PROP
    PROP -- "суперечність" --> REJ["читання відпадає"]
    PROP --> ORD{"порядок менший/більший<br/>не порушено?"}
    ORD -- "ні" --> REJ
    ORD -- "так" --> VAL["значення запиту<br/>або None"]

    VAL --> SING["Solver._single"]
    SING -- "жодного значення" --> E1["SolvingError<br/>розв'язати неможливо"]
    SING -- "значення різні" --> E2["SolvingError<br/>неоднозначно"]
    SING -- "усі однакові" --> ANS["Answer<br/>значення + одиниця"]
    UR --> ANS
```

Що робить кожен допоміжний файл у цій схемі:

| Файл | Де у схемі |
|---|---|
| `layout.py` | `Layout`: один варіант розташування; етапи його розширюють |
| `names.py` (`NameResolver`) | Етапи й перевірки перетворюють назву `AB` на позицію |
| `index.py` (`ProblemIndex`) | Етапи й перевірки швидко знаходять відношення задачі |
| `resolver.py` (`ElementResolver`) | `FactTranslator` перетворює елемент на змінну |
| `symbols.py` | Створення змінних і розбір формул для `Theory` |
| `equation.py`, `linear.py` | Усередині `Propagator`: рівняння, метод Гаусса |

Обидва «не вдалося» (`жодного значення`, `неоднозначно`) — це `SolvingError`, тобто відмова, а не збій (розділ 10). Хибне число замість помилки система не видає.

---

## 10. Помилки: відмова чи збій

Усі помилки системи успадковують `GeosolverError` (`geosolver/errors.py`). Вони сигналізують «система не зрозуміла або не може», а це нормальний результат.

| Помилка | Хто кидає | Типова причина |
|---|---|---|
| `PipelineError` | `Pipeline`, фабрика | Кроки зібрані неправильно або крок змінив зайве поле |
| `UDPipeError` | `analysis/udpipe/rest_source.py` | Сервіс недоступний або повернув неочікувану відповідь |
| `FormalSyntaxError` | `analysis/formal/engine/locator.py`, `engine/parser.py` | Запис не відповідає граматиці (`5 см 3 мм`, `1/2BC`), невідома одиниця |
| `FormalSemanticError` | `analysis/formal/semantics.py` | Запис правильний, але без геометричного змісту (невідома сутність, величину не можна виміряти в такій одиниці) |
| `GrammarError` | `analysis/formal/engine/parser.py` | Дефект самої граматики в даних: конфлікти, немає семантичної дії |
| `ExtractionError` | `analysis/extraction` | Є слово, якого не зрозуміли; запитів не один; порожня розмітка |
| `TaxonomyError` | `analysis/extraction/lexicon.py` | Словник умов не містить жодного слова-елемента (дефект даних) |
| `BindingError` | `binding/` | Елемент не вдається ототожнити, факти суперечать |
| `SolvingError` | `solving/` | Мало даних, неоднозначно, суперечлива умова |
| `BankError` | `bank/reader.py` | Файл банку має не той формат |

Як це використовує `ControlEvaluator._judge()` (`bank/control.py`):

```mermaid
flowchart TB
    R["pipeline.run(задача)"] --> W{"що сталося"}
    W -- "UDPipeError" --> CR1["crashed"]
    W -- "інша Exception, не GeosolverError" --> CR2["crashed<br/>баг у коді, треба виправити"]
    W -- "GeosolverError" --> D1{"очікувалась відмова?"}
    D1 -- "так" --> OK1["correct"]
    D1 -- "ні" --> RF["refused"]
    W -- "є Answer" --> D2{"очікувалась відмова?"}
    D2 -- "так" --> WR1["wrong<br/>видала число, хоч мала відмовити"]
    D2 -- "ні" --> D3{"число і одиниця збігаються<br/>допуск 0.01 ?"}
    D3 -- "так" --> OK2["correct"]
    D3 -- "ні" --> WR2["wrong"]
```

Тому в банку є 20 задач із правильною відповіддю «відмова»: вони перевіряють, що система не вигадує число там, де даних немає.

---

## 11. Файли даних

Змінюйте їх, а не код, щоб додати слово, формулу чи одиницю.

| Файл | Хто читає | Що там |
|---|---|---|
| `geosolver/pipeline/resources/pipelines.json` | `ApplicationFactory` | Склад конвеєрів |
| `geosolver/preprocessing/resources/uk.json` | `Rules.load` | Символи, службові фрази, форми «трикутник», гомогліфи |
| `geosolver/analysis/formal/resources/records_uk.lark` | `RecordLanguage.load` | Граматика формальних записів |
| `geosolver/analysis/formal/resources/record_lexicon_uk.json` | `RecordLanguage.load` | Токени записів |
| `geosolver/analysis/formal/resources/vocabulary_uk.json` | `Vocabulary.load` | Одиниці, довжини назв, формат маркера `REC` |
| `geosolver/analysis/udpipe/resources/udpipe.json` | `UDPipeSettings.load` | Адреса сервісу й точна назва моделі |
| `geosolver/analysis/extraction/resources/lexicon_uk.json` | `Lexicon.load` | Слова умови → поняття онтології |
| `geosolver/ontology/resources/taxonomy.json` | `Ontology.load` | Класи, елементи, ролі, відношення, формули, теореми, одиниці |
| `geosolver/bank/resources/columns.json` | `BankReader` | Назви колонок банку |
| `bank/tasks.xlsx`, `bank/demo.xlsx` | `BankReader` | Задачі (208 і 10) |
| `data/udpipe_snapshot/*.conllu` | `SnapshotConlluSource`, `CachedConlluSource` | Закомічена розмітка |

Файли, які створюються під час роботи й лежать у `.gitignore`: `data/cache/`, `data/reports/`, `data/conllu/`, `data/conllu_preprocessed/`.

---

## 12. Заборонені залежності між пакетами

`tests/test_architecture.py` перевіряє, який пакет що може імпортувати. Порушення робить тест червоним. Також перевіряються правила: немає вільних функцій (усе в класах), метод не довший за 20 рядків, клас не довший за 150.

```mermaid
flowchart BT
    model["model"]
    ontology["ontology"]
    pipeline["pipeline"]
    engine["analysis.formal.engine"]

    pipeline --> model
    preprocessing["preprocessing"] --> model
    preprocessing --> pipeline
    formal["analysis.formal"] --> model
    formal --> pipeline
    formal --> engine
    udpipe["analysis.udpipe"] --> model
    udpipe --> pipeline
    extraction["analysis.extraction"] --> model
    extraction --> pipeline
    extraction --> ontology
    binding["binding"] --> model
    binding --> pipeline
    binding --> ontology
    solving["solving"] --> model
    solving --> pipeline
    solving --> ontology
    bank["bank"] --> model
    bank --> pipeline
    application["application<br/>імпортує все"] --> preprocessing
    application --> formal
    application --> udpipe
    application --> extraction
    application --> binding
    application --> solving
    application --> bank
```

Що з цього випливає:
- `model` і `ontology` не імпортують нікого. `analysis.formal.engine` теж.
- **Жоден крок не імпортує інший крок.** `binding` не знає про `solving`, `extraction` не знає про `binding`. Єдиний, хто знає всіх, це `application`.
- Тому, щоб зрозуміти, що викликає що, дивіться не на `import`-и в кроках, а в `application/factory.py`: там видно весь склад.

---

## 13. Тести: що що перевіряє

Запуск: `pytest` (1102 тести, ~2 хв, мережа не потрібна). `pytest.ini` задає `pythonpath = .` і `testpaths = tests`.

| Каталог / файл | Що перевіряє |
|---|---|
| `test_architecture.py` | Правила з розділу 12 і обмеження розміру |
| `fakes.py` | `FakeConlluSource`: підробка UDPipe, повертає текст і рахує звернення |
| `temporary.py` | Фікстура `folder`: тимчасовий каталог, який зникає після тесту |
| `model/` | `ProblemState`, `EntityTable` |
| `pipeline/` | Контракти `requires/provides`, помилки конвеєра |
| `preprocessing/` | Пари «вхід → очікуваний текст» (`preprocessing_cases.json`), знак △ |
| `analysis/formal/` | Граматика, токени, семантика, випадки з `formal_cases.json` |
| `analysis/udpipe/` | Джерела розмітки: кеш, снапшот |
| `application/` | Видобування фактів, відмови на пошкоджених деревах, наскрізні й регресійні перевірки |
| `ontology/` | Таксономія й формули |
| `binding/` | Кожна стадія зв'язування (`problem_cases.json`) |
| `solving/` | Розв'язувач, лінійні системи, **усі 208 задач банку на закоміченій розмітці** (`test_bank_answers.py`) |
| `bank/` | Читач і оцінювач банку |

Тести не звертаються до мережі: розмітку їм дає або `FakeConlluSource`, або снапшот `data/udpipe_snapshot/`.

---

## 14. Хочу змінити X: куди йти

| Хочу… | Куди |
|---|---|
| Додати новий конвеєр або поміняти порядок кроків | `pipeline/resources/pipelines.json` (+ перевірить `Pipeline` при збірці) |
| Додати новий крок | клас-спадкоємець `PipelineStep` + рядок у словнику `builders` у `application/factory.py` + назва в `pipelines.json` |
| Додати слово до умов («апофема», «рівновеликий») | `analysis/extraction/resources/lexicon_uk.json`; якщо це нова граматична конструкція, ще й правило в `analysis/extraction/rules/` і рядок у `builder.py` у **правильному місці порядку** |
| Додати формулу | `ontology/resources/taxonomy.json`, масив `formulas` |
| Додати клас трикутника | `taxonomy.json`: `classes`, `incompatible`, формули з `concept` цього класу |
| Додати одиницю виміру | `analysis/formal/resources/vocabulary_uk.json` і `taxonomy.json` (`units`), для банку ще `bank/resources/columns.json` |
| Додати форму формального запису | `analysis/formal/resources/records_uk.lark` + метод у `analysis/formal/actions.py` |
| Виправити текст до UDPipe (символи, службові фрази) | `preprocessing/resources/uk.json` або `preprocessing/steps.py` |
| Змінити модель UDPipe | `analysis/udpipe/resources/udpipe.json` (потім оновити снапшот: `python -m scripts.run_bank --snapshot`) |
| Зрозуміти, чому задача відхилилась | `python -m geosolver "текст"`: перше ім'я помилки з розділу 10 скаже, на якому етапі |
| Зрозуміти, чому в банку є `refused` | `python -m scripts.run_control` (звіт у `data/reports/tasks.txt`) |
| Додати задачі в банк | `bank/tasks.xlsx` (колонки з `columns.json`), потім `python -m scripts.run_control` (нову розмітку підтягне з мережі й збереже у снапшот) |
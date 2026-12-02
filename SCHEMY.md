## 1. Конвеєр

```mermaid
flowchart LR
    T["Текст задачі"] --> P["1-7. Препроцесинг<br/>preprocessing/"]
    P --> F["8. Формальні записи<br/>analysis/formal/"]
    F --> U["9. Розмітка UDPipe<br/>analysis/udpipe/"]
    U --> E["10. Видобування фактів<br/>analysis/extraction/"]
    E --> B["11. Зв'язування<br/>binding/"]
    B --> S["12. Розв'язувач<br/>solving/"]
    S --> A["Відповідь<br/>або помилка"]

    ST[("ProblemState<br/>незмінний, проходить крізь усі кроки<br/>requires / provides перевіряє Pipeline")]
    ST -.-> P
    ST -.-> S

    ONTO[("ontology/taxonomy.json<br/>елементи, формули, одиниці")]
    E -.-> ONTO
    B -.-> ONTO
    S -.-> ONTO
```

---

## 2. Приклад: що відбувається з однією задачею

Задача: `Визначте градусну міру кута B трикутника ABC, якщо ∠A + ∠C = 70°.`

```mermaid
flowchart TB
    R["raw_text<br/>Визначте градусну міру кута B трикутника ABC, якщо ∠A + ∠C = 70°."]
    R --> S5["Крок 5: назви → плейсхолдери<br/>кута ENT1 трикутника ENT2, якщо ∠ENT3 + ∠ENT4 = 70°<br/>entities: ENT1=B, ENT2=ABC, ENT3=A, ENT4=C"]
    S5 --> S8["Крок 8: запис вирізано в маркер<br/>text: ...якщо REC1<br/>equations: REC1 = Sum(∠A, ∠C) = 70 deg"]
    S8 --> S9["Крок 9: UDPipe розбирає речення<br/>conllu: дерево залежностей"]
    S9 --> S10["Крок 10: факти з дерева<br/>запит: градусна міра кута B<br/>рівняння з REC1 бере готовим"]
    S10 --> S11["Крок 11: кут A і кут C<br/>стають елементами задачі"]
    S11 --> S12["Крок 12: A + C = 70 і A + B + C = 180<br/>B = 110"]
    S12 --> ANS["Answer: 110 deg"]
```

---

## 3. Видобування фактів (крок 10)

```mermaid
flowchart TB
    C["conllu від UDPipe"] --> RD["ConlluReader<br/>речення й токени"]
    RD --> MF["MentionFinder<br/>знайти слова-елементи<br/>сторона, висота, кут..."]
    MF --> DR["ProblemDraft<br/>чернетка: елементи, факти,<br/>які токени вже зрозумілі"]

    subgraph RULES["15 правил по черзі, кожне = одна граматична конструкція"]
        direction LR
        R1["TriangleRule<br/>рівнобедрений трикутник"] --> R2["DrawnToRule<br/>висота до основи"] --> R3["MidpointRule<br/>M і N середини сторін"] --> R4["ValueRule<br/>число + одиниця"] --> R5["QueryRule<br/>що шукати"]
    end

    DR --> RULES
    RULES --> COV{"CoverageCheck<br/>жодне слово не лишилось<br/>незрозумілим?"}
    COV -- "лишилось слово" --> ERR["ExtractionError<br/>задача відхилена"]
    COV -- "усе зрозуміло, запит один" --> PR["Problem<br/>елементи + факти + запит"]
```

---

## 4. Розв'язувач (крок 12)

```mermaid
flowchart TB
    P["Problem"] --> LS["LayoutSearch<br/>усі розумні читання:<br/>яка сторона стандартного трикутника<br/>що означає"]
    P --> TH["Theory<br/>формули з taxonomy.json<br/>A + B + C = 180 та інші"]

    LS --> LOOP{"для кожного читання"}
    LOOP --> FT["FactTranslator<br/>факти → рівняння"]
    FT --> PR["Propagator<br/>виводить усе, що можна:<br/>LinearStep (Гаусс),<br/>JointStep (два рівняння разом),<br/>рівняння з однією невідомою"]
    TH --> PR

    PR -- "суперечність або<br/>від'ємна довжина" --> REJ["читання відкинуте"]
    PR --> VAL["значення запиту"]

    VAL --> SING{"Solver._single"}
    SING -- "жодного значення" --> E1["SolvingError<br/>розв'язати неможливо"]
    SING -- "значення різні" --> E2["SolvingError<br/>неоднозначно"]
    SING -- "усі однакові" --> ANS["Answer"]
```

---

## 5. Чому система не видає хибних чисел

```mermaid
flowchart TB
    R["pipeline.run(задача)"] --> W{"що сталося"}
    W -- "GeosolverError<br/>система не зрозуміла або не може" --> D1{"очікувалась відмова?"}
    D1 -- "так" --> OK1["correct"]
    D1 -- "ні" --> RF["refused"]
    W -- "є Answer" --> D2{"очікувалась відмова?"}
    D2 -- "так" --> WR1["wrong<br/>видала число, хоч мала відмовити"]
    D2 -- "ні" --> D3{"число й одиниця збігаються?"}
    D3 -- "так" --> OK2["correct"]
    D3 -- "ні" --> WR2["wrong"]
    W -- "інша Exception, баг у коді" --> CR["crashed"]
```

Результат на банку з 208 задач: correct 208, refused 0, wrong 0, crashed 0.

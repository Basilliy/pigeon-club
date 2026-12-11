# 03. Архітектура

Етап 3, раунд 2 «Архітектура». **Статус: погоджено кандидатом 2026-12-11 о 15:22 без заперечень.** Хід суперечки записано в `docs/03-arch-debate.md`.

Вхід: погоджений стек `docs/03-tech-spec.md`; аналіз `docs/01-analysis.md` (розділи 3, 4, 5.5, 6); план `docs/02-plan.md` (кроки 1–14, «Модель даних», Додатки А і Б). Аналіз і план заново не робляться. Імена таблиць, полів, статусів, аномалій і функцій — ті самі, що в плані.

Як читати документ:

- Розділ 1 — принципи, з яких випливає все інше, і рішення, які важко змінити (ADR).
- Розділи 2–8 — діаграми. До кожної: що вона показує і яке рішення з неї випливає.
- Розділ 9 — контракти модулів (сигнатури) і схема бази.
- Розділи 10–12 — альтернативи, слабкі місця, розбіжності з планом і специфікацією технологій.
- Усі діаграми — Mermaid. Кожну перевірено відтворенням `mmdc` 11.16.0 (розділ 13).

---

## 1. Принципи і рішення, які важко змінити

Принципи взято з аналізу (розділ 6.2) і плану; тут вони стають правилами залежностей між модулями.

1. **Журнал подій лише доповнюється, результат рахується під час читання.** Збереженого результату немає ніде (П10, інваріанти 7, 9, 10).
2. **Ядро не знає про ввід-вивід.** `pigeon/core/` імпортує лише стандартну бібліотеку і `pigeon/core/model.py`. Ні HTTP, ні бази, ні годинника сервера.
3. **Одна функція розрахунку.** Протокол, сторінка і статистика сезону беруть результат лише з `compute_race`; число швидкості в текст перетворює лише `speed_token` (головне правило розділу 5.5 аналізу, Т13.5).
4. **Протокольні адреси заморожені**, усе інше — під `/api/v1/` (рішення 4 аналізу).
5. **Симулятор не має спільного коду із застосунком** (розділ 2.6 специфікації; ruff `TID251`).
6. **Синхронна модель виконання**: обробники `def`, синхронне сховище (розділ 2.2 специфікації).

### ADR (рішення, які важко змінити)

| № | Рішення | Чому | Ціна зміни |
|---|---|---|---|
| ADR-1 | Журнал подій у шести таблицях плану; результат не зберігається | Запізнілий `power_on` прибирає птаха (П10); збережений результат довелося б перераховувати за правилами для кожного типу події | Перехід на збережені результати потребує правил інвалідації для кожного типу події |
| ADR-2 | `arrival`, `power_on`, `clock_check` — одна таблиця `timer_events` з ключем (`timer_id`, `seq`) | `seq` спільний для трьох типів (`F-7`, камінь 8.2.6); окремі таблиці не дали б бази зловити повтор ключа між типами (Т7.4) | Розділення таблиць ламає ідемпотентність між типами |
| ADR-3 | Моменти — `BIGINT` мікросекунд скрізь: у базі, ядрі, тестах | Р-3; без перетворень на межах (розділ 3, п. 4 специфікації) | Зміна типу — міграція всіх колонок часу і всіх тестових очікувань |
| ADR-4 | Читання для розрахунку — одна транзакція `REPEATABLE READ READ ONLY` | Усі `SELECT` контексту бачать один знімок бази; результат — функція від множини подій, що реально існувала в момент читання | Низька; зміна рівня ізоляції — один рядок |
| ADR-5 | Відповідь протоколу — готовий текст із ядра (`to_protocol` повертає `str`) | Токен `1250.00` (Т5.5) не можна віддати через стандартну серіалізацію JSON | Низька, але будь-яка серіалізація поверх ламає формат |

RFC не потрібні: спірні питання цього етапу (технології) закрито в раунді 1, а спірні питання прочитання протоколу (`A-1`, `A-10`) належать аналізу.

---

## 2. Контекст і контейнери (C4, рівні 1 і 2)

```mermaid
flowchart LR
  member["Член клубу<br/>(браузер)"]
  owner["Власник птаха"]
  club["Клуб<br/>(подія race)"]
  checker["Сценарій перевірки<br/>компанії"]
  subgraph compose["docker compose (проєкт pigeon-club)"]
    direction LR
    sim["simulator<br/>Python, stdlib<br/>python -m simulator run"]
    app["app<br/>Python, Starlette, uvicorn<br/>:8080"]
    db[("db<br/>PostgreSQL 18.7<br/>том pgdata")]
    subgraph testprofile["профіль test"]
      tests["tests<br/>ruff, mypy, pytest"]
      testdb[("test-db<br/>PostgreSQL 18.7<br/>tmpfs")]
    end
  end
  member -->|"GET /, /api/v1/..."| app
  owner -->|"POST /events (ring_replaced)"| app
  club -->|"POST /events (race)"| app
  checker -->|"POST /events, GET /races/{id}/results"| app
  sim -->|"POST /events, GET /races/{id}/results"| app
  app -->|"SQL, пул до 10 зʼєднань"| db
  tests -->|"SQL"| testdb
  tests -.->|"лише групи persist_*: HTTP"| app
```

Діаграма показує, хто говорить із застосунком і які сервіси піднімає compose (`M-1`). Рішення з неї: назовні опубліковано лише порт `app`; симулятор, сценарій перевірки і майбутній мобільний застосунок — рівноправні клієнти одного HTTP-протоколу (`M-3`); `test-db` окрема і живе на `tmpfs`, тому тести не можуть зіпсувати дані рецензента в `db` (Р-12).

---

## 3. Взаємодія компонентів (C4, рівень 3)

```mermaid
flowchart TB
  subgraph pigeon["пакет pigeon (сервіс app)"]
    main["__main__.main()<br/>налаштування, очікування бази,<br/>схема, пул, uvicorn"]
    web["web.create_app(storage)<br/>маршрути, коди Р-9,<br/>JSON для 404/405/500"]
    ingest["ingest.normalize(body)<br/>Р-4, Р-5, Р-6, попередження"]
    storage["storage.PostgresStorage<br/>append, load_race_context,<br/>load_all, list_conflicts, ping"]
    schema[["schema.sql"]]
    static[["static/index.html"]]
    subgraph core["core (чисті функції, без вводу-виводу)"]
      model["model<br/>dataclass-и, content_of"]
      moments["moments<br/>parse_moment, format_moment"]
      clock["clock.true_time"]
      rings["rings.class_of, same_bird"]
      race["race.compute_race"]
      protocol["protocol.to_protocol,<br/>speed_token, render_json"]
      season["season.season_reliability"]
    end
  end
  subgraph simpkg["пакет simulator (сервіс simulator)"]
    smain["__main__<br/>run, once, verify"]
    gen["generator.generate,<br/>cycle_plan"]
    sender["sender.send_event,<br/>self_check"]
    sfile[["season.json"]]
  end
  pg[("PostgreSQL")]

  main --> web
  main --> storage
  main --> schema
  web --> ingest
  web --> storage
  web --> race
  web --> protocol
  web --> season
  web --> moments
  web --> static
  ingest --> moments
  ingest --> model
  storage --> model
  storage --> pg
  race --> clock
  race --> rings
  race --> model
  season --> race
  season --> rings
  protocol --> model
  clock --> model
  smain --> gen
  smain --> sender
  gen --> sfile
  sender -->|"HTTP"| web
```

Стрілка означає «імпортує або викликає». Рішення з діаграми: залежності йдуть лише вниз, до `core`; `core` нічого не знає про `web` і `storage`, тому всі приклади П1 … П11 тестуються без бази й HTTP (рішення 3 аналізу). `storage` повертає обʼєкти `core.model`, а не рядки бази, тож ядро не залежить від схеми. Пакет `simulator` повʼязаний із `pigeon` лише через HTTP. Порівняння вмісту за Р-11 (`content_of`) лежить у `core.model`, щоб `storage` не імпортував `ingest`.

Відносно розкладу папок (розділ 4 специфікації технологій) додано один модуль: `pigeon/core/model.py` з типами даних ядра.

---

## 4. Послідовності

### 4.1. Приймання події `POST /events`

```mermaid
sequenceDiagram
  autonumber
  participant C as Відправник
  participant U as uvicorn
  participant W as web.post_events (def, пул потоків)
  participant N as ingest.normalize
  participant S as storage.append
  participant P as psycopg_pool
  participant D as PostgreSQL

  C->>U: POST /events (одна подія JSON)
  U->>W: Request
  W->>W: body = request.body() (байти, без огляду на Content-Type)
  W->>N: normalize(body)
  alt тіло не розбирається
    N-->>W: Invalid(reason)
    W-->>C: 400 {"status":"invalid","reason":...} і рядок журналу
  else подія нормалізована
    N-->>W: Normalized(event, raw, warnings)
    W->>S: append(normalized)
    S->>P: connection(timeout=5)
    alt пул не дав зʼєднання або база впала
      P-->>S: PoolTimeout або OperationalError
      S-->>W: StorageUnavailable
      W-->>C: 503 {"status":"unavailable"}
    else зʼєднання є
      S->>D: BEGIN, потім INSERT ... ON CONFLICT (ключ) DO NOTHING RETURNING ключ
      alt рядок вставлено
        opt подія race
          S->>D: INSERT race_entries, INSERT race_distances
        end
        S->>D: COMMIT
        S-->>W: ACCEPTED
        W-->>C: 200 {"status":"accepted"} (+ "warnings")
      else ключ уже є
        Note over S,D: одночасний повтор чекає на COMMIT першого запиту, потім INSERT нічого не вставляє
        S->>D: SELECT наявний рядок (для race ще записи й відстані)
        S->>S: content_of(наявний) == content_of(новий)? (Р-11)
        alt вміст той самий
          S->>D: COMMIT
          S-->>W: DUPLICATE
          W-->>C: 200 {"status":"duplicate"}
        else вміст інший
          S->>D: INSERT event_conflicts ... ON CONFLICT DO NOTHING, потім COMMIT
          S-->>W: CONFLICT
          W-->>C: 200 {"status":"conflict"} і рядок журналу event_conflict
        end
      end
    end
  end
```

Діаграма показує повний шлях однієї події і всі відповіді Р-9. Рішення з неї: відповідь 2xx іде лише після `COMMIT` (`P-3`, камінь 8.3.1); повтор розпізнає унікальний ключ бази, а не попереднє читання (камінь 8.3.6, Т7.10); порівняння вмісту і запис конфлікту робляться в тій самій транзакції, тож наявний рядок ніколи не змінюється (`A-12`). Неочікуваний виняток будь-де дає 500 через обробник винятків застосунку (на діаграмі не показано).

### 4.2. Читання результатів `GET /races/{race_id}/results`

```mermaid
sequenceDiagram
  autonumber
  participant C as Клієнт
  participant W as web.get_results (def)
  participant S as storage.load_race_context
  participant D as PostgreSQL
  participant R as core.race.compute_race
  participant T as core.clock.true_time
  participant G as core.rings.class_of
  participant F as core.protocol.to_protocol

  C->>W: GET /races/R%201/results
  W->>W: race_id = "R 1" (шлях уже декодовано)
  W->>S: load_race_context("R 1")
  S->>D: BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY
  S->>D: SELECT races WHERE race_id
  alt перегонів немає
    S->>D: COMMIT
    S-->>W: None
    W-->>C: 404 {"error":"race_not_found"}
  else перегони є
    S->>D: SELECT race_entries ORDER BY position, SELECT race_distances
    S->>D: SELECT timer_events WHERE type = 'arrival' AND race_id
    S->>D: SELECT timer_events WHERE timer_id IN (таймери цих arrival) AND type IN ('power_on','clock_check')
    S->>D: SELECT ring_replacements (усі)
    S->>D: COMMIT
    S-->>W: RaceContext(race, timer_events, replacements)
    W->>R: compute_race(race, timer_events, replacements)
    loop кожен запис entries
      R->>G: class_of(replacements, ring)
      loop кожен кандидат-захід
        R->>T: true_time(події годинника таймера, seq, clock)
        T-->>R: Known(момент, підстава) або Unknown(причина)
      end
    end
    R-->>W: RaceOutcome(entries, anomalies)
    W->>F: to_protocol(outcome)
    F-->>W: текст JSON
    W-->>C: 200 application/json, масив за R-1
  end
```

Діаграма показує, що читання — це завантаження контексту з бази і чисті функції ядра; збереженого результату немає (ADR-1). Рішення з неї: події годинника вибираються за `timer_id` таймерів, які мають захід цих перегонів, а не за `race_id`, бо в `power_on` і `clock_check` його немає (камінь Т8.5, Т8.10); усі `SELECT` виконуються в одному знімку (ADR-4); 404 віддається лише для невідомих перегонів, а «ніхто не долетів» — це 200 і `[]` (`A-15`).

### 4.3. Робота симулятора

```mermaid
sequenceDiagram
  autonumber
  participant M as simulator.__main__ (run)
  participant G as generator
  participant SD as sender
  participant A as app

  M->>G: прочитати season.json, generate(season)
  G-->>M: 41 подія і позначка late для кожної
  loop поки app не відповів 200
    M->>A: GET /healthz
  end
  loop цикл n = 1, 2, 3, ...
    M->>G: cycle_plan(події, seed = SIM_SEED + n)
    G-->>M: основна група, потім пізня, повтор з імовірністю 0,2
    loop кожна подія плану
      M->>SD: send_event(подія)
      loop поки немає 2xx або 4xx
        SD->>A: POST /events (таймаут 5 с)
        alt 2xx
          A-->>SD: accepted, duplicate або conflict
          opt conflict
            SD->>SD: друк SIM CONFLICT event=...
          end
        else 4xx
          A-->>SD: 400
          SD->>SD: друк SIM REJECTED, цикл невдалий
        else 5xx, таймаут або розрив
          SD->>SD: SIM RETRY (перша невдача, далі раз на 10), пауза 1 с
        end
      end
    end
    M->>SD: self_check(expected_results)
    loop SIM-R1 ... SIM-R4
      SD->>A: GET /races/{race_id}/results
    end
    SD-->>M: SIM CHECK PASS races=4 або SIM CHECK FAIL race=...
    M->>M: пауза SIM_PAUSE_S
  end
```

Діаграма показує режим `run`; `once` — один цикл і вихід з кодом 0 або 1; `verify` — лише `self_check`. Рішення з неї: симулятор знає лише HTTP-протокол (`M-3`); генератор детермінований, тож з другого циклу всі події — повтори, і база від симулятора не росте (крок 11 плану, камінь 8.4.5); пізня група йде після основної, тому кожен цикл перевіряє, що запізнілі події змінюють результат (Т11.7).

---

## 5. Стани

### 5.1. Стан годинника таймера

```mermaid
stateDiagram-v2
  [*] --> S0
  state "Перший сегмент: зсув 0, clock правильний (F-10)" as S0
  state "Сегмент без звірки: зсув невідомий (A-2)" as SU
  state "Сегмент зі звіркою: зсув із найближчої звірки (A-1, A-4)" as SK

  S0 --> SU: power_on
  S0 --> SK: clock_check без power_on перед ним (A-4)
  SU --> SK: clock_check
  SU --> SU: power_on
  SK --> SK: ще одна clock_check
  SK --> SU: power_on
```

Діаграма показує, у якому стані годинник таймера в точці з номером `seq`, якщо пройти події таймера за зростанням `seq`. Цей стан ніде не зберігається: `true_time` щоразу виводить його з усіх подій таймера, бо запізніла подія з меншим `seq` переписує минуле (П10). Наслідки для заходу: у `S0` момент дорівнює `clock` (`first_segment`); у `SU` — `Unknown(no_check_in_segment)`; у `SK` — зсув найближчої звірки після заходу, інакше найближчої перед (`check_after`, `check_before`). Перехід `SK → SK` з іншим зсувом за читанням А неможливий (`F-9`), а за читанням Б очікуваний (розділ 2.6 специфікації); правило дає правильний момент за обома читаннями скрізь, крім заходів після єдиної звірки сегмента.

### 5.2. Стан птаха (запису `entries`) у перегонах

```mermaid
stateDiagram-v2
  [*] --> no_distance: немає додатної відстані для loft_id
  [*] --> no_arrival: є відстань, кандидатів немає
  no_arrival --> finished: дійшов arrival або ring_replaced, захід після release_at з відомим часом
  no_arrival --> only_before_release: дійшов arrival не пізніше release_at
  no_arrival --> clock_unknown: дійшов arrival у сегменті без звірки
  only_before_release --> finished: дійшов arrival після release_at
  clock_unknown --> finished: дійшла clock_check у сегменті заходу
  finished --> clock_unknown: дійшов запізнілий power_on між заходом і звіркою (П10)
  finished --> finished: дійшов раніший придатний захід
  note right of finished
    doubtful = так, якщо є кандидат
    з невідомим часом, який міг бути
    раніше (A-3, П11)
  end note
```

Діаграма показує статуси з розділу 3.4 аналізу і плану (крок 4) як функцію від множини подій: кожна стрілка — прихід однієї події; показано головні переходи, а не всі можливі. Рішення з неї: статус не зберігається і може змінюватися в обидва боки (інваріант 10); `no_distance` залежить лише від події `race` і тому не змінюється подіями таймерів; у відповідь протоколу потрапляє лише `finished`, а решта статусів видно на `GET /api/v1/races/{race_id}` (крок 13).

---

## 6. Класи

```mermaid
classDiagram
  direction LR
  class Entry {
    +str ring
    +str loft_id
  }
  class Race {
    +str race_id
    +int release_at
    +tuple~Entry~ entries
    +Mapping~str, Decimal~ distances
  }
  class TimerEvent {
    +str timer_id
    +int seq
    +str type
    +Optional~int~ clock
    +Optional~int~ true_time
    +Optional~str~ race_id
    +Optional~str~ ring
  }
  class RingReplacement {
    +str old_ring
    +str new_ring
  }
  class Known {
    +int moment
    +str basis
    +Optional~int~ check_seq
  }
  class Unknown {
    +str reason
  }
  class EntryResult {
    +str ring
    +str loft_id
    +str status
    +Optional~str~ arrival_ring
    +Optional~str~ timer_id
    +Optional~int~ seq
    +Optional~int~ arrived_at
    +Optional~str~ clock_basis
    +Optional~int~ flight_us
    +Optional~Fraction~ speed
    +bool doubtful
  }
  class Anomaly {
    +str kind
    +Optional~str~ ring
    +Optional~str~ timer_id
    +Optional~int~ segment_start_seq
  }
  class RaceOutcome {
    +str race_id
    +int release_at
    +tuple~EntryResult~ entries
    +tuple~Anomaly~ anomalies
  }
  class RaceContext {
    +Race race
    +tuple~TimerEvent~ timer_events
    +tuple~RingReplacement~ replacements
  }
  class BirdStart {
    +str race_id
    +int release_at
    +str ring
    +str status
    +bool doubtful
  }
  class BirdRow {
    +tuple~str~ rings
    +int starts
    +int finished
    +int not_recorded
    +int unconfirmed
    +bool always_lost
    +tuple~BirdStart~ races
  }
  class Normalized {
    +Race | TimerEvent | RingReplacement event
    +str raw
    +tuple~str~ warnings
    +key() tuple
  }
  class Invalid {
    +str reason
  }
  class AppendResult {
    <<enumeration>>
    ACCEPTED
    DUPLICATE
    CONFLICT
  }
  class Storage {
    <<interface>>
    +ping() None
    +append(Normalized) AppendResult
    +load_race_context(str) Optional~RaceContext~
    +load_all() SeasonContext
    +list_conflicts() list~ConflictRow~
  }
  class PostgresStorage {
    -ConnectionPool pool
  }
  class SeasonContext {
    +tuple~Race~ races
    +tuple~TimerEvent~ timer_events
    +tuple~RingReplacement~ replacements
  }
  class ConflictRow {
    +str received_at
    +str kind
    +str key
    +str raw
  }
  class StorageUnavailable {
    <<exception>>
  }
  class core_functions {
    <<module functions>>
    +true_time(clock_events, seq, clock) Known | Unknown
    +class_of(replacements, ring) frozenset~str~
    +same_bird(replacements, a, b) bool
    +compute_race(race, timer_events, replacements) RaceOutcome
    +speed_token(Fraction) str
    +to_protocol(RaceOutcome) str
    +season_reliability(races, timer_events, replacements) list~BirdRow~
    +content_of(event) tuple
  }

  Race "1" *-- "many" Entry
  RaceContext o-- Race
  RaceContext o-- "many" TimerEvent
  RaceContext o-- "many" RingReplacement
  SeasonContext o-- "many" Race
  RaceOutcome *-- "many" EntryResult
  RaceOutcome *-- "many" Anomaly
  BirdRow *-- "many" BirdStart
  Storage <|.. PostgresStorage
  Storage ..> Normalized
  Storage ..> AppendResult
  Storage ..> RaceContext
  Storage ..> StorageUnavailable
  core_functions ..> Known
  core_functions ..> Unknown
  core_functions ..> RaceOutcome
  core_functions ..> BirdRow
```

Діаграма показує типи даних ядра (`pigeon/core/model.py`), протокол сховища і функції ядра. Усі dataclass-и незмінні (`frozen=True`). Рішення з неї: моменти — `int` мікросекунд (ADR-3), метри — `Decimal`, швидкість — `Fraction`, тож `float` не має де зʼявитися (mypy це перевіряє); `Storage` — протокол, а не базовий клас, тож тести підставляють власне сховище для 503 і 500 (Т1.2, Т7.17, Т8.9, Т13.7); `compute_race` отримує ті самі три аргументи, що в плані, і `RaceContext` лише пакує їх. Поля `EntryResult` — ті самі, що в кроці 4 плану (`arrival_ring`, `timer_id`, `seq`, `arrived_at`, `clock_basis`, `doubtful`); `flight_us` перетворюється на `flight_seconds` лише у відповіді `/api/v1/`.

---

## 7. Активність: алгоритм розрахунку результатів

```mermaid
flowchart TD
  start(["compute_race(race, timer_events, replacements)"]) --> dedup["Правило 1: прибрати записи з повтореним кільцем,<br/>аномалія duplicate_entry_ring"]
  dedup --> arr["Правило 2: заходи перегонів =<br/>arrival з race_id = race.race_id і з ring"]
  arr --> cls["class_of для кілець записів<br/>(класи кілець із усіх replacements)"]
  cls --> each{"Є ще запис?"}
  each -- ні --> anom["Правило 11: аномалія inconsistent_clock_checks<br/>для сегментів із заходами і різними зсувами"]
  anom --> out(["RaceOutcome"])
  each -- так --> dist{"Відстань для loft_id є і більша за 0?"}
  dist -- ні --> nd["status = no_distance"] --> each
  dist -- так --> cand["Правило 4: кандидати = заходи з тим самим кільцем<br/>або з кільцем, якого немає в записах,<br/>але з того самого класу"]
  cand --> hasc{"Кандидати є?"}
  hasc -- ні --> na["status = no_arrival"] --> each
  hasc -- так --> tt["Правило 6: true_time для кожного кандидата<br/>за подіями годинника його таймера"]
  tt --> elig{"Є кандидат із відомим моментом,<br/>строго пізнішим за release_at?"}
  elig -- так --> pick["Правило 7: обрати найменший момент;<br/>за рівності менший timer_id, далі менший seq"]
  pick --> speed["Правило 10: політ = момент − release_at (мкс);<br/>speed = Fraction(метри) × 60 000 000 / політ"]
  speed --> doubt["doubtful = є кандидат із невідомим моментом,<br/>крім пізніших заходів того самого таймера"]
  doubt --> fin["status = finished"] --> each
  elig -- ні --> unk{"Є кандидат із невідомим моментом?"}
  unk -- так --> cu["status = clock_unknown"] --> each
  unk -- ні --> obr["status = only_before_release"] --> each

  out --> proto(["to_protocol: лише finished;<br/>сортування за точною speed спаданням, далі ring зростанням;<br/>speed_token: c = floor(speed × 100 + 1/2), текст c div 100 . c mod 100"])
```

Діаграма показує правила 1–11 кроку 4 плану і крок 5 (`to_protocol`) у тому порядку, в якому їх виконує код. Рішення з неї: кожна гілка закінчується рівно одним статусом, тож запис не може «загубитися» без причини; округлення одне і лише на виході, а сортування — за точним `Fraction` (камені 8.2.7, 8.2.8); той самий `RaceOutcome` іде і в протокол, і в `/api/v1/races/{race_id}`, і в `season_reliability` (Т13.5).

---

## 8. ERD бази даних

```mermaid
erDiagram
  races ||--o{ race_entries : "entries, одна транзакція"
  races ||--o{ race_distances : "distances_m, одна транзакція"
  races |o..o{ timer_events : "arrival.race_id, без FK"

  races {
    text race_id PK
    bigint release_at "мкс від епохи UTC"
    text raw "сире тіло"
    timestamptz received_at "лише діагностика"
  }
  race_entries {
    text race_id PK, FK
    integer position PK "номер у entries, з 0"
    text ring
    text loft_id
  }
  race_distances {
    text race_id PK, FK
    text loft_id PK
    numeric meters "NUMERIC(18,6)"
  }
  timer_events {
    text timer_id PK
    bigint seq PK
    text type "arrival, power_on, clock_check"
    bigint clock "NULL лише для power_on"
    bigint true_time "лише clock_check"
    text race_id "лише arrival, може бути NULL"
    text ring "лише arrival, може бути NULL"
    text raw
    timestamptz received_at
  }
  ring_replacements {
    text old_ring PK
    text new_ring PK
    text raw
    timestamptz received_at
  }
  event_conflicts {
    bigint id PK "GENERATED ALWAYS AS IDENTITY"
    text kind UK "race, timer_event"
    text key_text UK
    text raw_sha256 UK "64 hex"
    text raw
    timestamptz received_at
  }
```

Діаграма показує шість таблиць плану (крок 7, «Модель даних») з тими самими назвами полів. Рішення з неї: зовнішні ключі є лише там, де дані приходять однією подією (`race_entries`, `race_distances`); звʼязок `timer_events.race_id` → `races` логічний, без зовнішнього ключа, бо `arrival` може прийти раніше за `race` або для перегонів, яких не буде (`A-25`, `F-8`); `ring_replacements` і `event_conflicts` ні на що не посилаються. Таймер і голубʼятня не повʼязані (`A-6`).

---

## 9. Контракти модулів і схема

### 9.1. Модулі і сигнатури

| Модуль | Публічне | Залежить від |
|---|---|---|
| `pigeon/core/model.py` | dataclass-и розділу 6; `content_of(event) -> tuple` (нормалізований вміст за Р-11: `Decimal` порівнюється за значенням, порядок `entries` значущий) | stdlib |
| `pigeon/core/moments.py` | `parse_moment(value: object) -> tuple[int, tuple[str, ...]] \| FieldError`; `format_moment(us: int) -> str` | stdlib |
| `pigeon/core/clock.py` | `true_time(clock_events: Iterable[TimerEvent], seq: int, clock: int) -> Known \| Unknown` | `model` |
| `pigeon/core/rings.py` | `class_of(replacements, ring) -> frozenset[str]`; `same_bird(replacements, a, b) -> bool` | `model` |
| `pigeon/core/race.py` | `compute_race(race, timer_events, replacements) -> RaceOutcome` | `model`, `clock`, `rings` |
| `pigeon/core/protocol.py` | `speed_token(speed: Fraction) -> str`; `to_protocol(outcome) -> str`; `render_json(value) -> str` (серіалізатор, що пише `Token` як є) | `model` |
| `pigeon/core/season.py` | `season_reliability(races, timer_events, replacements) -> list[BirdRow]` | `model`, `race`, `rings` |
| `pigeon/ingest.py` | `normalize(body: bytes) -> Normalized \| Invalid` | `core.model`, `core.moments` |
| `pigeon/storage.py` | `Storage` (протокол), `PostgresStorage(pool)`, `StorageUnavailable`, `apply_schema(conn)` | `core.model`, psycopg |
| `pigeon/web.py` | `create_app(storage: Storage, static_dir: Path) -> Starlette` | усе вище, Starlette |
| `pigeon/__main__.py` | `main() -> int` | `web`, `storage`, uvicorn |
| `simulator/generator.py` | `generate(season: dict) -> list[tuple[dict, bool]]` (подія, `late`); `cycle_plan(events, seed: int) -> list[dict]` | stdlib |
| `simulator/sender.py` | `send_event(target, event, retry_pause_s) -> SendOutcome`; `self_check(target, expected) -> bool` | stdlib |
| `simulator/__main__.py` | `main(argv) -> int`, режими `run`, `once`, `verify` | `generator`, `sender` |

### 9.2. Маршрути

Усі обробники — `def` (модель виконання розділу 2.2 специфікації).

| Метод і шлях | Обробник | Читає | Відповіді |
|---|---|---|---|
| `POST /events` | `post_events` | `normalize`, `append` | 200, 400, 503, 500 (Р-9) |
| `GET /races/{race_id}/results` | `get_results` | `load_race_context`, `compute_race`, `to_protocol` | 200, 404, 503, 500 |
| `GET /healthz` | `healthz` | `ping` (`SELECT 1`) | 200, 503 |
| `GET /api/v1/races` | `api_races` | `load_all`, `compute_race` | 200, 503 |
| `GET /api/v1/races/{race_id}` | `api_race` | `load_race_context`, `compute_race`, `speed_token` | 200, 404, 503 |
| `GET /api/v1/birds` | `api_birds` | `load_all`, `season_reliability` | 200, 503 |
| `GET /api/v1/conflicts` | `api_conflicts` | `list_conflicts` | 200, 503 |
| `GET /` | `index` | `static/index.html` | 200 |
| будь-який інший | обробники винятків 404, 405, 500 | — | JSON-тіло (Р-9) |

### 9.3. Старт процесу (`main`)

1. Читає `DATABASE_URL` (обовʼязкова) і `PORT` (за замовчуванням 8080). Немає `DATABASE_URL` → рядок `config_error`, код 1 (Т1.3).
2. Пробує зʼєднатися щосекунди до 60 с. Не вийшло → `db_unreachable`, код 1.
3. Виконує `schema.sql` в одній транзакції під `pg_advisory_xact_lock` (два процеси на одній базі не створюють схему одночасно). Помилка → `schema_error`, код 1.
4. Відкриває `ConnectionPool(min_size=1, max_size=10, timeout=5, check=ConnectionPool.check_connection)`; `connect_timeout=5`, `statement_timeout=5s`.
5. Запускає `uvicorn.Server` з `create_app(PostgresStorage(pool), static_dir)` на `0.0.0.0:PORT`. Після зупинки сервера закриває пул.

Журнал — модуль `logging` у стандартний вивід, один рядок на подію журналу: `рівень код ключ=значення …`, наприклад `WARNING event_conflict status=200 kind=timer_event key=T1#1` (Р-10).

### 9.4. Схема (`pigeon/schema.sql`)

Тут точність важлива, тому наведено повністю.

```sql
CREATE TABLE IF NOT EXISTS races (
  race_id     text PRIMARY KEY,
  release_at  bigint NOT NULL,              -- мкс від 1970-01-01T00:00:00Z (Р-3)
  raw         text NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS race_entries (
  race_id  text NOT NULL REFERENCES races (race_id),
  position integer NOT NULL CHECK (position >= 0),
  ring     text NOT NULL,
  loft_id  text NOT NULL,
  PRIMARY KEY (race_id, position)
);
CREATE TABLE IF NOT EXISTS race_distances (
  race_id text NOT NULL REFERENCES races (race_id),
  loft_id text NOT NULL,
  meters  numeric(18, 6) NOT NULL,
  PRIMARY KEY (race_id, loft_id)
);
CREATE TABLE IF NOT EXISTS timer_events (
  timer_id    text NOT NULL,
  seq         bigint NOT NULL,
  type        text NOT NULL CHECK (type IN ('arrival', 'power_on', 'clock_check')),
  clock       bigint,
  true_time   bigint,
  race_id     text,
  ring        text,
  raw         text NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (timer_id, seq),
  CHECK (type = 'power_on' OR clock IS NOT NULL),
  CHECK ((type = 'clock_check') = (true_time IS NOT NULL)),
  CHECK (type = 'arrival' OR (race_id IS NULL AND ring IS NULL))
);
CREATE INDEX IF NOT EXISTS timer_events_race_id ON timer_events (race_id) WHERE type = 'arrival';
CREATE TABLE IF NOT EXISTS ring_replacements (
  old_ring    text NOT NULL,
  new_ring    text NOT NULL,
  raw         text NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (old_ring, new_ring)
);
CREATE TABLE IF NOT EXISTS event_conflicts (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  kind        text NOT NULL CHECK (kind IN ('race', 'timer_event')),
  key_text    text NOT NULL,
  raw         text NOT NULL,
  raw_sha256  text NOT NULL CHECK (raw_sha256 ~ '^[0-9a-f]{64}$'),
  received_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (kind, key_text, raw_sha256)
);
```

Три обмеження `CHECK` у `timer_events` — це «три правила присутності полів» з кроку 7 плану. Частковий індекс за `race_id` обслуговує запит «усі `arrival` перегонів R» (розділ 4.2).

---

## 10. Альтернативи архітектури

| Альтернатива | Чому ні |
|---|---|
| Таблиця результатів, яку оновлює приймання | Запізнілий `power_on` робить збережене хибним (П10); потрібні правила перерахунку для кожного типу події (ADR-1) |
| Одна таблиця `events` з `jsonb` | Втрачаються типи й обмеження полів, ключі різних типів подій опиняються в одному виразі; `jsonb` змінює сире тіло (Т7.16, розділ 3, п. 5 специфікації) |
| Окрема таблиця для кожного типу події таймера | Повтор ключа (`timer_id`, `seq`) між типами база не зловить (ADR-2, Т7.4) |
| Проєкції з подій (CQRS) з перебудовою | Та сама ідея «рахувати з журналу», але з другим сховищем і механізмом перебудови; для обсягу клубу кеш не потрібен (рішення 1 аналізу) |
| Ядро з класами-сутностями і станом (`Bird`, `Timer` зі змінними полями) | Стан довелося б оновлювати в порядку надходження; чисті функції від множини подій простіше перевірити перестановками (Т2.18, Т4.19) |
| Читання контексту в `READ COMMITTED` | Кожен `SELECT` бачив би свій знімок; результат був би функцією від множини подій, якої в базі ніколи не було одночасно (ADR-4) |

---

## 11. Слабкі місця

1. **`/api/v1/birds` і `/api/v1/races` читають усю базу і рахують усі перегони на кожен запит.** Для клубу (десятки перегонів, сотні птахів) це дешево. Якщо стане повільно — кеш перед ядром із ключем «найбільший `received_at` у журналі»; ядро не змінюється.
2. **`load_race_context` читає всі події годинника таймерів, а не лише події навколо заходу.** Історія таймера за кілька сезонів — тисячі рядків; це прийнятно. Звужувати вибірку за `seq` небезпечно: сегмент визначають `power_on` з будь-яким `seq`.
3. **Усі `ring_replacements` читаються на кожен запит.** Класи кілець глобальні (`A-7`), тож інакше не можна. Тисячі рядків — прийнятно.
4. **Власний серіалізатор `render_json`.** Потрібен, щоб токен `1250.00` пройшов і у відповідь `/api/v1/` (Т13.5). Це код, якого могло б не бути; захист — Т5.5, Т5.7, Т13.5.
5. **Один процес застосунку.** Масштабування на кілька екземплярів не заважає нічого в коді (стану в памʼяті немає, ідемпотентність у базі), але compose і README описують один.
6. **Аномалія `inconsistent_clock_checks` за читанням Б не є дефектом таймера** (розділ 5.1; розділ 8, п. 6 специфікації). Назву визначає план; архітектура лише передає аномалію на сторінку.

---

## 12. Розбіжності

З планом і специфікацією технологій діаграми не розходяться: назви таблиць, полів, статусів, підстав годинника, аномалій і функцій узято звідти. Нижче — що архітектура додає.

1. **Модуль `pigeon/core/model.py`** — у розкладі папок специфікації технологій (розділ 4) його немає. Він потрібен, щоб `storage` і `core` мали спільні типи без залежності `storage → ingest`.
2. **ADR-4, `REPEATABLE READ READ ONLY` для читання** — у плані рівень ізоляції не названо. Це не змінює жодного тесту плану.
3. **`speed_token` і `render_json`** — план називає лише `to_protocol` як «єдине місце округлення». `speed_token` — та сама функція, винесена окремо, щоб `/api/v1/races/{race_id}` віддавав «той самий токен, що в протоколі» (крок 13) без другого округлення.
4. **Частковий індекс `timer_events_race_id`** — план просить «індекс за `race_id`»; частковий (`WHERE type = 'arrival'`) — уточнення, а не відхилення.

---

## 13. Перевірка діаграм

Кожен блок `mermaid` цього файлу витягнуто скриптом у окремий файл у `/tmp` і відтворено командою `mmdc -i <файл>.mmd -o <файл>.svg` (mermaid-cli 11.16.0). Результат записано в `docs/03-arch-debate.md` разом із вихідною пропозицією. Контрольний прогін із навмисно зіпсованою діаграмою дає ненульовий код виходу, тож перевірка здатна впасти.

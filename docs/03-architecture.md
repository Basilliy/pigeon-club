# 03. Архітектура

Етап 3, раунд 2 «Архітектура». **Статус: погоджено кандидатом 2026-12-11 о 15:22 без заперечень; доопрацьовано того самого дня за вердиктом критика (див. нижче).** Хід суперечки записано в `docs/03-arch-debate.md`.

## Що змінено за зауваженнями

Спроба 2. Підстава: вердикт критика `docs/04-critique.md` (`VERDICT: FAIL`), рішення кандидата `docs/04-decisions.md`, доопрацьований план `docs/02-plan.md` (розділ «Що змінено за зауваженнями»), доопрацьована `docs/03-tech-spec.md` (те саме). Того, що не оскаржувалося, не переписано. Змінені діаграми знову перевірено `mmdc` (розділ 13).

**Блокувальний дефект 2: обробник `POST /events` не може прочитати тіло — прийнято.** Попередній текст (`body = request.body()` у синхронному `def`) у starlette 1.10.0 дає обʼєкт співпрограми, а не байти; відтворено запуском (специфікація, розділ 2.2). Тепер кожен обробник — тонкий `async def`: читає запит і викликає одну синхронну функцію з нового модуля `pigeon/service.py` через `run_in_threadpool`. Сховище і ядро виконуються лише в робочих потоках. `create_app` загортає сховище в `LoopGuard`: виклик сховища з потоку циклу подій дає виняток і 500. Тест `tests/http/test_event_loop_guard.py` перевіряє це окремо. Змінено: принцип 6, діаграма компонентів (розділ 3), послідовності 4.1 і 4.2, діаграма класів (розділ 6), розділ 9.1, 9.2.

**Наслідки блокувального дефекту 1 (метри) — приведено у відповідність до плану.**

- `race_distances.meters` — `text` з `CHECK` на граматику JSON-числа (ERD, розділ 8; схема, розділ 9.4).
- `Race.distances` — `Mapping[str, str]`: токен числа, а не `Decimal` (діаграма класів).
- Новий модуль `pigeon/core/numbers.py`: `NumberToken`, `number_key` (рівність за значенням для Р-11), `token_to_int` (Р-5, Р-6), `meters_value` (межі Р-8). Діаграма компонентів, класів, розділ 9.1.
- `no_distance` тепер і для метрів поза межами Р-8 (діаграма стану птаха, діаграма активності).
- Р-9: тіла 404 `{"error":"not_found"}` і 405 `{"error":"method_not_allowed"}` (розділ 9.2).

**Неблокувальні зауваження критика до цього документа.**

| № | Зауваження | Що зроблено |
|---|---|---|
| 4 | Діаграма станів годинника суперечить правилу плану: захід між `power_on` і пізнішою звіркою за текстом має невідомий час, а за Т2.2 — відомий | Прийнято. Діаграму 5.1 перероблено: стан — це стан сегмента з точки зору одного заходу, і він залежить від усіх подій сегмента, а не від подій до заходу. Переходи — прихід подій у будь-якому порядку |
| 4 (дрібне) | `GET /api/v1/races/{race_id}` читає через `load_race_context`, а план — через `load_all` | Названо в розділі 12 як свідоме відхилення з причиною; виконавець іде за архітектурою |
| 6 | ADR-4 не каже, як задати рівень ізоляції лише для читання | Прийнято. ADR-4 і послідовність 4.2: `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY` першим оператором транзакції; перевірено на PostgreSQL 18.7, що наступна транзакція того самого зʼєднання з пулу — `read committed` і пише без помилки |
| Зауваження архітектора 2 | Аномалія `inconsistent_clock_checks` не розрізняє два випадки | Без змін у логіці: план лишив одну аномалію і дав їй текст для сторінки, кандидат лишив читання А. Розділ 11, пункт 6 уточнено |
| 1, 2, 3, 5, 7, 8, 9, 10 | Інші | Не стосуються цього документа; виправлено в плані, специфікації технологій або адресовано оркестраторові |

**Рішення кандидата.** Читання А для `clock_check` лишається: діаграма 5.1 описує саме його. Позначка сумнівного результату у власному API: поле `doubtful` в `EntryResult` і у відповіді `GET /api/v1/races/{race_id}` уже є; змін не потрібно.

### Спроба 4: правки за ревʼю коду (2026-12-11)

Підстава: вердикт ревʼюера `docs/06-code-review.md` (`VERDICT: FAIL`; блокувальний дефект: подія `race` із числом метрів у близько мільйона цифр зупиняє застосунок під час читання) і рішення планувальника в розділі «Спроба 4: правки за ревʼю коду» `docs/02-plan.md` (завдання В4-1 … В4-11). Рішення ухвалив план; цей документ приведено у відповідність. Незгоди з рішеннями плану немає.

| Що | Де в цьому документі | Завдання плану |
|---|---|---|
| `post_events` перевіряє `Content-Length` і читає тіло через `request.stream()` з межею 1 048 576 байт; понад межу — 413 `body_too_large`, тіло не читається в памʼять цілком. Спосіб перевірено запуском на starlette 1.10.0 і uvicorn 0.54.0 (розділ 9.2) | послідовність 4.1; розділ 9.2 (код обробника, вимір, рядок 413 у таблиці) | В4-6 |
| `MAX_METERS_TOKEN = 100` у `numbers.py`; `meters_value` першим рядком повертає `None` для довшого токена | розділ 9.1; діаграма класів; активність; ERD і коментар схеми 9.4 | В4-1, В4-2 |
| `meters_value` один раз на `loft_id`; словник «кільце → заходи»; `RingIndex` будує граф замін один раз на виклик | розділ 9.1; послідовність 4.2; діаграма класів; активність | В4-3 … В4-5 |
| Публічна `is_identifier` в `ingest.py`; `race_results` і `race_detail` дають 404 для `race_id`, який не є ідентифікатором, без звернення до сховища (`%00` давав 500) | розділ 9.1; послідовність 4.2; розділ 9.2 | В4-7 |
| `races_list` упорядковує за моментом `release_at`, а не за текстом | розділ 9.1 | В4-8 |
| `format_moment` переїжджає в `moments.py`, як і було в цьому документі | розділ 9.1 (примітка) | В4-9 |
| Виміряна вартість читання | розділ 11, пункти 1–3 | — |

Змінені діаграми (послідовності 4.1 і 4.2, класи, активність, ERD) знову відтворено `mmdc`: розділ 13.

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
6. **Сховище і ядро — лише в робочих потоках** (доопрацьовано): кожен обробник — тонкий `async def`, який читає запит і викликає одну функцію `pigeon/service.py` через `run_in_threadpool`; сховище загорнуто в `LoopGuard` (розділ 2.2 специфікації).

### ADR (рішення, які важко змінити)

| № | Рішення | Чому | Ціна зміни |
|---|---|---|---|
| ADR-1 | Журнал подій у шести таблицях плану; результат не зберігається | Запізнілий `power_on` прибирає птаха (П10); збережений результат довелося б перераховувати за правилами для кожного типу події | Перехід на збережені результати потребує правил інвалідації для кожного типу події |
| ADR-2 | `arrival`, `power_on`, `clock_check` — одна таблиця `timer_events` з ключем (`timer_id`, `seq`) | `seq` спільний для трьох типів (`F-7`, камінь 8.2.6); окремі таблиці не дали б бази зловити повтор ключа між типами (Т7.4) | Розділення таблиць ламає ідемпотентність між типами |
| ADR-3 | Моменти — `BIGINT` мікросекунд скрізь: у базі, ядрі, тестах | Р-3; без перетворень на межах (розділ 3, п. 4 специфікації) | Зміна типу — міграція всіх колонок часу і всіх тестових очікувань |
| ADR-4 | Читання для розрахунку — одна транзакція `REPEATABLE READ READ ONLY`. Спосіб (доопрацьовано): `with pool.connection() as conn, conn.transaction():`, і першим оператором транзакції — `conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")`. Атрибути зʼєднання `isolation_level` і `read_only` не вживаються | Усі `SELECT` контексту бачать один знімок бази; результат — функція від множини подій, що реально існувала в момент читання. `SET TRANSACTION` діє лише на поточну транзакцію, тож зʼєднання повертається в пул у стані за замовчуванням. **[вимір]** PostgreSQL 18.7, psycopg 3.3.9, пул з одного зʼєднання: у транзакції читання — `repeatable read`, `read_only = on`, чужий `INSERT` між двома `SELECT` не видно; наступна транзакція того самого зʼєднання — `read committed`, `read_only = off`, `INSERT` проходить. Для порівняння: атрибути зʼєднання лишаються після повернення в пул, і наступний `INSERT` падає з `ReadOnlySqlTransaction` | Низька; зміна рівня ізоляції — один рядок |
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
    web["web.create_app(storage)<br/>async def обробники: лише читають запит<br/>і викликають run_in_threadpool;<br/>коди Р-9, JSON для 404/405/500"]
    service["service<br/>синхронні функції для пулу потоків:<br/>ingest_event, race_results, race_detail,<br/>races_list, birds, conflicts, health"]
    guard["storage.LoopGuard<br/>виклик з потоку циклу подій → виняток"]
    ingest["ingest.normalize(body)<br/>Р-4, Р-5, Р-6, попередження"]
    storage["storage.PostgresStorage<br/>append, load_race_context,<br/>load_all, list_conflicts, ping"]
    schema[["schema.sql"]]
    static[["static/index.html"]]
    subgraph core["core (чисті функції, без вводу-виводу)"]
      model["model<br/>dataclass-и, content_of"]
      numbers["numbers<br/>NumberToken, number_key,<br/>token_to_int, meters_value"]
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
  web -->|"run_in_threadpool"| service
  web --> guard
  web --> static
  guard --> storage
  service --> ingest
  service --> guard
  service --> race
  service --> protocol
  service --> season
  service --> moments
  ingest --> moments
  ingest --> numbers
  ingest --> model
  storage --> model
  storage --> pg
  model --> numbers
  race --> clock
  race --> rings
  race --> numbers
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

Стрілка означає «імпортує або викликає». Рішення з діаграми: `web` не викликає ні сховища, ні ядра напряму — лише функції `service` через `run_in_threadpool`, а сховище доходить до `service` тільки через `LoopGuard` (доопрацьовано за дефектом 2); залежності йдуть лише вниз, до `core`; `core` нічого не знає про `web` і `storage`, тому всі приклади П1 … П11 тестуються без бази й HTTP (рішення 3 аналізу). `storage` повертає обʼєкти `core.model`, а не рядки бази, тож ядро не залежить від схеми. Пакет `simulator` повʼязаний із `pigeon` лише через HTTP. Порівняння вмісту за Р-11 (`content_of`) лежить у `core.model`, щоб `storage` не імпортував `ingest`.

Відносно первісного розкладу папок (розділ 4 специфікації технологій) додано модуль `pigeon/core/model.py` з типами даних ядра, а за вердиктом критика — `pigeon/service.py` і `pigeon/core/numbers.py`. Розклад у специфікації доповнено тими самими назвами.

---

## 4. Послідовності

### 4.1. Приймання події `POST /events`

```mermaid
sequenceDiagram
  autonumber
  participant C as Відправник
  participant W as web.post_events (async def, цикл подій)
  participant X as service.ingest_event (робочий потік)
  participant N as ingest.normalize
  participant S as LoopGuard, потім storage.append
  participant P as psycopg_pool
  participant D as PostgreSQL

  C->>W: POST /events (одна подія JSON)
  alt заголовок Content-Length з цифр і більший за MAX_BODY = 1 048 576
    W-->>C: 413 {"status":"invalid","reason":"body_too_large"}, тіло не читається
  else
  W->>W: читати request.stream() частинами, рахувати байти (без огляду на Content-Type)
  alt прочитано понад MAX_BODY байт
    W-->>C: 413 body_too_large, читання припинено, рядок журналу event_invalid
  else тіло до MAX_BODY байт
  W->>X: await run_in_threadpool(ingest_event, storage, body)
  X->>N: normalize(body)
  alt тіло не розбирається
    N-->>X: Invalid(reason)
    X-->>W: ServiceResponse(400, {"status":"invalid","reason":...}) і рядок журналу
    W-->>C: 400
  else подія нормалізована
    N-->>X: Normalized(event, raw, warnings)
    X->>S: append(normalized)
    S->>S: LoopGuard: у цьому потоці циклу подій немає, отже далі
    S->>P: connection(timeout=5)
    alt пул не дав зʼєднання або база впала
      P-->>S: PoolTimeout або OperationalError
      S-->>X: виняток StorageUnavailable
      X-->>W: виняток StorageUnavailable
      W-->>C: 503 {"status":"unavailable"} (обробник винятків)
    else зʼєднання є
      S->>D: BEGIN, потім INSERT ... ON CONFLICT (ключ) DO NOTHING RETURNING ключ
      alt рядок вставлено
        opt подія race
          S->>D: INSERT race_entries, INSERT race_distances (метри як текст токена)
        end
        S->>D: COMMIT
        S-->>X: ACCEPTED
        X-->>W: ServiceResponse(200, {"status":"accepted"} + "warnings")
        W-->>C: 200
      else ключ уже є
        Note over S,D: одночасний повтор чекає на COMMIT першого запиту, потім INSERT нічого не вставляє
        S->>D: SELECT наявний рядок (для race ще записи й відстані)
        S->>S: content_of(наявний) == content_of(новий)? (Р-11, метри через number_key)
        alt вміст той самий
          S->>D: COMMIT
          S-->>X: DUPLICATE
          X-->>W: ServiceResponse(200, {"status":"duplicate"})
          W-->>C: 200
        else вміст інший
          S->>D: INSERT event_conflicts ... ON CONFLICT DO NOTHING, потім COMMIT
          S-->>X: CONFLICT
          X-->>W: ServiceResponse(200, {"status":"conflict"}) і рядок журналу event_conflict
          W-->>C: 200
        end
      end
    end
  end
  end
  end
```

Діаграма показує повний шлях однієї події і всі відповіді Р-9. Рішення з неї: тіло довше за 1 048 576 байт не читається в памʼять цілком і дає 413 (спроба 4, ревʼю коду); у циклі подій виконується лише читання тіла і побудова відповіді, усе інше — у робочому потоці (доопрацьовано за дефектом 2); відповідь 2xx іде лише після `COMMIT` (`P-3`, камінь 8.3.1); повтор розпізнає унікальний ключ бази, а не попереднє читання (камінь 8.3.6, Т7.10); порівняння вмісту і запис конфлікту робляться в тій самій транзакції, тож наявний рядок ніколи не змінюється (`A-12`). `StorageUnavailable` перетворюють на 503, а будь-який інший виняток (зокрема `StorageCalledOnEventLoop`) на 500 обробники винятків застосунку.

### 4.2. Читання результатів `GET /races/{race_id}/results`

```mermaid
sequenceDiagram
  autonumber
  participant C as Клієнт
  participant W as web.get_results (async def, цикл подій)
  participant X as service.race_results (робочий потік)
  participant S as LoopGuard, потім storage.load_race_context
  participant D as PostgreSQL
  participant R as core.race.compute_race
  participant T as core.clock.true_time
  participant G as core.rings.RingIndex
  participant F as core.protocol.to_protocol

  C->>W: GET /races/R%201/results
  W->>W: race_id = "R 1" (шлях уже декодовано)
  W->>X: await run_in_threadpool(race_results, storage, "R 1")
  Note over X: is_identifier(race_id)? Якщо ні (наприклад, U+0000), одразу ServiceResponse(404), сховище не викликається
  X->>S: load_race_context("R 1")
  S->>D: BEGIN, потім SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY
  S->>D: SELECT races WHERE race_id
  alt перегонів немає
    S->>D: COMMIT
    S-->>X: None
    X-->>W: ServiceResponse(404, {"error":"race_not_found"})
    W-->>C: 404
  else перегони є
    S->>D: SELECT race_entries ORDER BY position, SELECT race_distances
    S->>D: SELECT timer_events WHERE type = 'arrival' AND race_id
    S->>D: SELECT timer_events WHERE timer_id IN (таймери цих arrival) AND type IN ('power_on','clock_check')
    S->>D: SELECT ring_replacements (усі)
    S->>D: COMMIT (зʼєднання повертається в пул у стані read committed)
    S-->>X: RaceContext(race, timer_events, replacements)
    X->>R: compute_race(race, timer_events, replacements)
    R->>G: RingIndex(replacements), один раз на виклик
    R->>R: meters_value один раз на loft_id, словник кільце → заходи перегонів
    loop кожен запис entries
      R->>G: class_of(ring) (клас запамʼятовується)
      loop кожен кандидат-захід
        R->>T: true_time(події годинника таймера, seq, clock)
        T-->>R: Known(момент, підстава) або Unknown(причина)
      end
    end
    R-->>X: RaceOutcome(entries, anomalies)
    X->>F: to_protocol(outcome)
    F-->>X: текст JSON
    X-->>W: ServiceResponse(200, текст)
    W-->>C: 200 application/json, масив за R-1
  end
```

Діаграма показує, що читання — це завантаження контексту з бази і чисті функції ядра; збереженого результату немає (ADR-1). Рішення з неї: і завантаження, і розрахунок виконуються в робочому потоці; події годинника вибираються за `timer_id` таймерів, які мають захід цих перегонів, а не за `race_id`, бо в `power_on` і `clock_check` його немає (камінь Т8.5, Т8.10); усі `SELECT` виконуються в одному знімку, а рівень ізоляції задає `SET TRANSACTION` лише для цієї транзакції (ADR-4, доопрацьовано); 404 віддається лише для невідомих перегонів, а «ніхто не долетів» — це 200 і `[]` (`A-15`).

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

### 5.1. Стан годинника таймера для одного заходу (доопрацьовано)

```mermaid
stateDiagram-v2
  state "Z: перед заходом немає power_on, у сегменті немає звірок. Момент = clock (first_segment, F-10)" as Z
  state "U: перед заходом є power_on, у сегменті заходу немає звірок. Unknown(no_check_in_segment) (A-2)" as U
  state "K: у сегменті заходу є звірка. Зсув найближчої звірки після заходу, інакше перед (check_after, check_before; A-1, A-4)" as K

  [*] --> Z: дійшов сам arrival
  Z --> K: дійшла clock_check у сегмент заходу, до або після заходу (Т2.9)
  Z --> U: дійшов power_on із меншим seq, звірок у новому сегменті немає
  U --> K: дійшла clock_check у сегмент заходу, до або після заходу (Т2.2)
  U --> U: ще power_on, звірок немає
  note left of K
    Ще одна звірка або power_on,
    після якого звірка лишилася
    в сегменті, стан не змінюють
    (може змінитися лише звірка,
    від якої береться зсув)
  end note
  K --> U: power_on відрізав усі звірки (П10)
```

Діаграма показує, як змінюється стан годинника для одного заходу (`timer_id`, `seq` = s), коли події його таймера доходять у будь-якому порядку. Сегмент заходу — події між найближчим `power_on` перед s і найближчим `power_on` після s; стан залежить від **усіх** подій сегмента, зокрема від звірок із більшим `seq`, ніж у заходу. Попередня версія діаграми описувала прохід подій за зростанням `seq` і через це суперечила плану (неблокувальне зауваження 4 вердикту): за нею захід між `power_on` і пізнішою звіркою мав би невідомий час, а за Т2.2 він має відомий. Рішення з діаграми: стан ніде не зберігається, `true_time` щоразу виводить його з усіх подій таймера; повернення в `Z` неможливе, бо події лише додаються; перехід `K → U` — це П10, коли запізнілий `power_on` прибирає птаха. Звірки з різними зсувами в стані `K` за читанням А неможливі (`F-9`), а за читанням Б очікувані; правило дає правильний момент за обома читаннями скрізь, крім заходів після єдиної звірки сегмента (розділ 2.6 специфікації). Кандидат лишив читання А (`docs/04-decisions.md`, рішення 1).

### 5.2. Стан птаха (запису `entries`) у перегонах

```mermaid
stateDiagram-v2
  [*] --> no_distance: для loft_id немає відстані, вона ≤ 0 або поза межами Р-8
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

Діаграма показує статуси з розділу 3.4 аналізу і плану (крок 4) як функцію від множини подій: кожна стрілка — прихід однієї події; показано головні переходи, а не всі можливі. Рішення з неї: статус не зберігається і може змінюватися в обидва боки (інваріант 10); `no_distance` залежить лише від події `race` (немає відстані, відстань ≤ 0 або поза межами 10^−30 ≤ метри < 10^30 за Р-8) і тому не змінюється подіями таймерів; у відповідь протоколу потрапляє лише `finished`, а решта статусів видно на `GET /api/v1/races/{race_id}` (крок 13).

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
    +Mapping~str, str~ distances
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
  class StorageCalledOnEventLoop {
    <<exception>>
  }
  class LoopGuard {
    -Storage inner
    +кожен метод Storage: спершу перевірка, що в потоці немає циклу подій
  }
  class NumberToken {
    <<str>>
    точний текст JSON-числа з тіла
  }
  class ServiceResponse {
    +int status
    +str body
  }
  class service_functions {
    <<module functions, робочий потік>>
    +ingest_event(storage, body) ServiceResponse
    +race_results(storage, race_id) ServiceResponse
    +race_detail(storage, race_id) ServiceResponse
    +races_list(storage) ServiceResponse
    +birds(storage) ServiceResponse
    +conflicts(storage) ServiceResponse
    +health(storage) ServiceResponse
  }
  class RingIndex {
    +RingIndex(replacements)
    +class_of(ring) frozenset~str~
  }
  class number_functions {
    <<module functions>>
    +number_key(token) tuple
    +token_to_int(token, lo, hi) Optional~int~
    +MAX_METERS_TOKEN = 100
    +meters_value(token) Optional~Fraction~
  }
  class core_functions {
    <<module functions>>
    +true_time(clock_events, seq, clock) Known | Unknown
    +class_of(replacements, ring) frozenset~str~ через RingIndex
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
  Storage <|.. LoopGuard
  LoopGuard o-- Storage
  LoopGuard ..> StorageCalledOnEventLoop
  service_functions ..> Storage
  service_functions ..> ServiceResponse
  service_functions ..> core_functions
  number_functions ..> NumberToken
  core_functions ..> number_functions
  core_functions ..> RingIndex
  Storage ..> Normalized
  Storage ..> AppendResult
  Storage ..> RaceContext
  Storage ..> StorageUnavailable
  core_functions ..> Known
  core_functions ..> Unknown
  core_functions ..> RaceOutcome
  core_functions ..> BirdRow
```

Діаграма показує типи даних ядра (`pigeon/core/model.py`), протокол сховища і функції ядра. Усі dataclass-и незмінні (`frozen=True`). Рішення з неї: моменти — `int` мікросекунд (ADR-3), метри — токен `str` (текст JSON-числа; доопрацьовано за дефектом 1), швидкість — `Fraction`, тож `float` не має де зʼявитися (mypy це перевіряє); `Storage` — протокол, а не базовий клас, тож тести підставляють власне сховище для 503 і 500 (Т1.2, Т7.17, Т8.9, Т13.7); `LoopGuard` теж реалізує `Storage`, і `create_app` загортає в нього будь-яке передане сховище; функції `service` — єдине, що викликають обробники, і всі вони повертають `ServiceResponse` (код і готовий текст JSON); `compute_race` отримує ті самі три аргументи, що в плані, і `RaceContext` лише пакує їх. Поля `EntryResult` — ті самі, що в кроці 4 плану (`arrival_ring`, `timer_id`, `seq`, `arrived_at`, `clock_basis`, `doubtful`); `flight_us` перетворюється на `flight_seconds` лише у відповіді `/api/v1/`.

---

## 7. Активність: алгоритм розрахунку результатів

```mermaid
flowchart TD
  start(["compute_race(race, timer_events, replacements)"]) --> dedup["Правило 1: прибрати записи з повтореним кільцем,<br/>аномалія duplicate_entry_ring"]
  dedup --> arr["Правило 2: заходи перегонів =<br/>arrival з race_id = race.race_id і з ring"]
  arr --> cls["Один раз на виклик: RingIndex(replacements),<br/>словник кільце → заходи перегонів,<br/>meters_value для кожного loft_id (спроба 4)"]
  cls --> each{"Є ще запис?"}
  each -- ні --> anom["Правило 11: аномалія inconsistent_clock_checks<br/>для сегментів із заходами і різними зсувами"]
  anom --> out(["RaceOutcome"])
  each -- так --> dist{"meters_value для loft_id не None?<br/>(відстань є, токен до 100 символів,<br/>більша за 0, у межах Р-8)"}
  dist -- ні --> nd["status = no_distance"] --> each
  dist -- так --> cand["Правило 4: кандидати = заходи з тим самим кільцем<br/>або з кільцем, якого немає в записах,<br/>але з того самого класу (пошук за словником)"]
  cand --> hasc{"Кандидати є?"}
  hasc -- ні --> na["status = no_arrival"] --> each
  hasc -- так --> tt["Правило 6: true_time для кожного кандидата<br/>за подіями годинника його таймера"]
  tt --> elig{"Є кандидат із відомим моментом,<br/>строго пізнішим за release_at?"}
  elig -- так --> pick["Правило 7: обрати найменший момент;<br/>за рівності менший timer_id, далі менший seq"]
  pick --> speed["Правило 10: політ = момент − release_at (мкс);<br/>speed = meters_value(токен) × 60 000 000 / політ"]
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
    text meters "токен JSON-числа символ у символ, до 100 символів"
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

Діаграма показує шість таблиць плану (крок 7, «Модель даних») з тими самими назвами полів. Рішення з неї: зовнішні ключі є лише там, де дані приходять однією подією (`race_entries`, `race_distances`); звʼязок `timer_events.race_id` → `races` логічний, без зовнішнього ключа, бо `arrival` може прийти раніше за `race` або для перегонів, яких не буде (`A-25`, `F-8`); `ring_replacements` і `event_conflicts` ні на що не посилаються. Таймер і голубʼятня не повʼязані (`A-6`). `race_distances.meters` — текст токена числа, а не числовий тип (доопрацьовано за дефектом 1: `numeric(18,6)` мовчки округлював довші числа).

---

## 9. Контракти модулів і схема

### 9.1. Модулі і сигнатури

| Модуль | Публічне | Залежить від |
|---|---|---|
| `pigeon/core/numbers.py` (нове) | `class NumberToken(str)` — точний текст JSON-числа; `MAX_METERS_TOKEN = 100` (спроба 4); `number_key(token) -> tuple` (знак, значущі цифри без нулів на краях, порядок першої значущої цифри; рівність за значенням для Р-11); `token_to_int(token, lo, hi) -> int \| None` (Р-6: перевіряє порядок до `int()`; Р-5: числовий ідентифікатор — лише запис без дробової частини й експоненти); `meters_value(token) -> Fraction \| None` — першим рядком: `len(token) > MAX_METERS_TOKEN` → `None` (спроба 4; так і база з уже записаним довшим токеном читається швидко); далі `None` для нуля, відʼємного й порядку поза 10^−30 ≤ метри < 10^30 (Р-8); інакше `Fraction(Decimal(token))`. Показник степеня довший за 30 цифр — одразу поза межами, без перетворення | stdlib |
| `pigeon/core/model.py` | dataclass-и розділу 6; `content_of(event) -> tuple` (нормалізований вміст за Р-11: метри порівнюються через `number_key`, порядок `entries` значущий) | `numbers`, stdlib |
| `pigeon/core/moments.py` | `parse_moment(value: object) -> tuple[int, tuple[str, ...]] \| FieldError`; `format_moment(us: int) -> str` (у коді спроби 3 її не було, перетворення жило як `_time` у `service`; план переносить його сюди, В4-9) | stdlib |
| `pigeon/core/clock.py` | `true_time(clock_events: Iterable[TimerEvent], seq: int, clock: int) -> Known \| Unknown` | `model` |
| `pigeon/core/rings.py` | `class RingIndex(replacements)` з методом `class_of(ring) -> frozenset[str]`: граф замін будується один раз у конструкторі, знайдений клас запамʼятовується для кожного свого кільця (спроба 4, В4-4); `class_of(replacements, ring) -> frozenset[str]` і `same_bird(replacements, a, b) -> bool` з тією самою поведінкою, через `RingIndex` | `model` |
| `pigeon/core/race.py` | `compute_race(race, timer_events, replacements) -> RaceOutcome`. Один виклик (спроба 4): один `RingIndex`; `meters_value` один раз на `loft_id`; словник «кільце → заходи цих перегонів» для пошуку кандидатів (В4-3 … В4-5); правила кроку 4 не змінюються | `model`, `numbers`, `clock`, `rings` |
| `pigeon/core/protocol.py` | `speed_token(speed: Fraction) -> str`; `to_protocol(outcome) -> str`; `render_json(value) -> str` (серіалізатор, що пише `Token` як є) | `model` |
| `pigeon/core/season.py` | `season_reliability(races, timer_events, replacements) -> list[BirdRow]` | `model`, `race`, `rings` |
| `pigeon/ingest.py` | `normalize(body: bytes) -> Normalized \| Invalid`; розбір — `json.loads(text, parse_int=NumberToken, parse_float=NumberToken, parse_constant=<кидає помилку>)`; токен метрів, довший за `MAX_METERS_TOKEN`, → `invalid_field:distances_m` до будь-якої іншої дії з ним (спроба 4, В4-2); публічна `is_identifier(text: str) -> bool` — та сама перевірка Р-5, що для рядкового ідентифікатора в події (В4-7) | `core.model`, `core.numbers`, `core.moments` |
| `pigeon/storage.py` | `Storage` (протокол), `PostgresStorage(pool)`, `LoopGuard(storage)` (нове), `StorageUnavailable`, `StorageCalledOnEventLoop` (нове), `apply_schema(conn)` | `core.model`, psycopg |
| `pigeon/service.py` (нове) | `ServiceResponse(status: int, body: str)`; синхронні `ingest_event(storage, body: bytes)`, `race_results(storage, race_id)`, `race_detail(storage, race_id)`, `races_list(storage)`, `birds(storage)`, `conflicts(storage)`, `health(storage)` — кожна повертає `ServiceResponse`; `StorageUnavailable` пропускає нагору. `race_results` і `race_detail` першим рядком: `race_id`, який не проходить `is_identifier`, → 404 `{"error":"race_not_found"}` без звернення до сховища (спроба 4, В4-7). `races_list` упорядковує за (момент `release_at` як ціле, `race_id`) (В4-8) | `ingest`, `storage`, `core` |
| `pigeon/web.py` | `create_app(storage: Storage, static_dir: Path) -> Starlette`: загортає `storage` у `LoopGuard`; обробники `async def`; обробники винятків | `service`, `storage` (лише `LoopGuard` і винятки), Starlette |
| `pigeon/__main__.py` | `main() -> int` | `web`, `storage`, uvicorn |
| `simulator/generator.py` | `generate(season: dict) -> list[tuple[dict, bool]]` (подія, `late`); `cycle_plan(events, seed: int) -> list[dict]` | stdlib |
| `simulator/sender.py` | `send_event(target, event, retry_pause_s) -> SendOutcome`; `self_check(target, expected) -> bool` | stdlib |
| `simulator/__main__.py` | `main(argv) -> int`, режими `run`, `once`, `verify` | `generator`, `sender` |

`LoopGuard` (точна поведінка, бо від неї залежить перевірка рішення `К9`):

```python
class LoopGuard:  # реалізує протокол Storage
    def __init__(self, inner: Storage) -> None: ...
    # кожен метод Storage: спершу _forbid_event_loop(імʼя_методу), потім виклик inner

def _forbid_event_loop(method: str) -> None:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return  # робочий потік: циклу подій немає
    raise StorageCalledOnEventLoop(method)
```

Тест `tests/http/test_event_loop_guard.py` (обовʼязковий, до кроку 7 плану): (а) метод `LoopGuard`, викликаний усередині `asyncio.run`, кидає `StorageCalledOnEventLoop`; (б) застосунок `create_app` із підставним сховищем, яке в кожному методі запамʼятовує, чи є в поточному потоці цикл подій, після `POST /events`, `GET /races/{race_id}/results`, `GET /healthz`, `GET /api/v1/races`, `GET /api/v1/races/{race_id}`, `GET /api/v1/birds` і `GET /api/v1/conflicts` показує, що жоден виклик не був у потоці з циклом подій. Пункт (б) падає, навіть якщо `LoopGuard` прибрати.

### 9.2. Маршрути

Доопрацьовано за дефектом 2 і за ревʼю коду (спроба 4). Кожен обробник — `async def` рівно такого вигляду, і нічого більше. `post_events` додатково обмежує тіло (план, В4-6):

```python
MAX_BODY = 1_048_576
TOO_LARGE = '{"status":"invalid","reason":"body_too_large"}'

async def post_events(request: Request) -> Response:
    length = request.headers.get("content-length")
    if length is not None and length.isdigit() and int(length) > MAX_BODY:
        return _too_large()                      # тіло не читається
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_BODY:
            return _too_large()                  # читання припинено
        chunks.append(chunk)
    r = await run_in_threadpool(service.ingest_event, storage, b"".join(chunks))
    return Response(r.body, status_code=r.status, media_type="application/json")

def _too_large() -> Response:                    # рядок журналу: WARNING event_invalid status=413 reason=body_too_large
    return Response(TOO_LARGE, status_code=413, media_type="application/json")
```

`await request.body()` у `post_events` більше не вживається: він читає все тіло в памʼять без межі. Перевірка `Content-Length` лише економить читання; гарантію межі дає підрахунок байтів у `request.stream()`, бо тіло без `Content-Length` (передача частинами) теж має бути обмежене.

**[вимір]** starlette 1.10.0, uvicorn 0.54.0, httpx 0.28.1, цей обробник із підставним сервісом, справжні HTTP-запити (Python 3.13.18; тимчасовий скрипт поза репозиторієм):

| Тіло | Відповідь | Що дійшло до сервісу | Наступний запит тим самим клієнтом |
|---|---|---|---|
| 100 байт, з `Content-Length` | 200 | 100 байт | 200 |
| 1 048 576 байт, з `Content-Length` | 200 | 1 048 576 байт | 200 |
| 1 048 577 байт, з `Content-Length` | 413, 0,04 с | нічого | 200 |
| 50 МіБ, з `Content-Length` | 413, 0,23 с | нічого | 200 |
| 1 048 576 байт частинами, без `Content-Length` | 200 | 1 048 576 байт | 200 |
| 1 048 577 байт частинами | 413 | нічого | 200 |
| 50 МіБ частинами | 413, 0,09 с | нічого | 200 |

Решта обробників такі самі, як `post_events` до межі тіла, але замість тіла беруть `request.path_params["race_id"]` або нічого. `storage` тут — уже загорнуте в `LoopGuard` сховище з `create_app`.

| Метод і шлях | Обробник | Функція `service` | Читає | Відповіді |
|---|---|---|---|---|
| `POST /events` | `post_events` | `ingest_event` | `normalize`, `append` | 200, 400, 413, 503, 500 (Р-9) |
| `GET /races/{race_id}/results` | `get_results` | `race_results` | `is_identifier`, `load_race_context`, `compute_race`, `to_protocol` | 200, 404, 503, 500 |
| `GET /healthz` | `healthz` | `health` | `ping` (`SELECT 1`) | 200, 503 |
| `GET /api/v1/races` | `api_races` | `races_list` | `load_all`, `compute_race` | 200, 503 |
| `GET /api/v1/races/{race_id}` | `api_race` | `race_detail` | `is_identifier`, `load_race_context`, `compute_race`, `speed_token` (див. розділ 12, п. 5) | 200, 404, 503 |
| `GET /api/v1/birds` | `api_birds` | `birds` | `load_all`, `season_reliability` | 200, 503 |
| `GET /api/v1/conflicts` | `api_conflicts` | `conflicts` | `list_conflicts` | 200, 503 |
| `GET /` | `index` | — (читає файл `static/index.html`, завантажений у `create_app` один раз) | — | 200 |
| тіло `POST /events` понад 1 048 576 байт | `post_events` сам, до сервісу | — | — | 413 `{"status":"invalid","reason":"body_too_large"}` (Р-9, спроба 4) |
| немає такої адреси | обробник винятку 404 | — | — | 404 `{"error":"not_found"}` (Р-9) |
| адреса є, метод не той | обробник винятку 405 | — | — | 405 `{"error":"method_not_allowed"}` (Р-9) |
| виняток `StorageUnavailable` | обробник винятку | — | — | 503 `{"status":"unavailable"}` |
| будь-який інший виняток | обробник винятку `Exception` | — | — | 500 `{"status":"error"}`, стек у журналі |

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
  meters  text NOT NULL                      -- токен JSON-числа з події, символ у символ (Р-8, Т7.19);
                                             -- normalize пропускає лише до 100 символів (спроба 4)
          CHECK (meters ~ '^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$'),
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

Три обмеження `CHECK` у `timer_events` — це «три правила присутності полів» з кроку 7 плану. `CHECK` на `race_distances.meters` — граматика JSON-числа (RFC 8259): у колонку не потрапить нічого, крім токена числа, а довжина токена не обмежена (Т6.8, Т7.19). Числом це поле робить `meters_value` у ядрі. Частковий індекс за `race_id` обслуговує запит «усі `arrival` перегонів R» (розділ 4.2).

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

1. **`/api/v1/birds` і `/api/v1/races` читають усю базу і рахують усі перегони на кожен запит; вартість — добуток кількості перегонів на кількість усіх подій таймерів.** Виміри (спроба 4): ревʼю на працюючому застосунку з 347 перегонами, 8246 подіями таймерів і 1196 замінами — 6,29 с і 3,76 с (`docs/06-code-review.md`, зауваження 3); планувальник на тих самих обсягах, лише розрахунок, Python 3.14.11 — 3,9 с і 3,8 с до правок і 0,93 с і 0,73 с після `RingIndex` (`docs/02-plan.md`, спроба 4). `statement_timeout` обмежує лише SQL, а не розрахунок. Для сезону клубу (десятки перегонів) це частки секунди. Якщо стане повільно — кеш перед ядром із ключем «найбільший `received_at` у журналі»; ядро не змінюється. Числа записано в `docs/MISSING.md`, розділ «Вартість читання».
2. **`load_race_context` читає всі події годинника таймерів, а не лише події навколо заходу; час заходу коштує добуток кількості заходів на кількість подій годинника того самого таймера.** Вимір планувальника (спроба 4): 2000 заходів і 10 000 подій `power_on` — 5,7 с, після правок 4,7 с; цей множник свідомо не усунуто, бо правка зачіпає найризикованішу функцію `true_time`, а такий обсяг потребує понад 12 000 окремих запитів. Звужувати вибірку за `seq` небезпечно: сегмент визначають `power_on` з будь-яким `seq`.
3. **Усі `ring_replacements` читаються на кожен запит.** Класи кілець глобальні (`A-7`), тож інакше не можна. До спроби 4 граф замін будувався заново для кожного запису, і вартість була добутком записів на всі заміни: за ревʼю, 100 записів і 100 000 замін — 17,79 с; за планувальником, 20 000 записів і 2000 замін — 24,9 с. Тепер `RingIndex` будує граф один раз на виклик: ті самі 20 000 і 2000 — 0,07 с; одна подія на 37 000 записів і 1196 замін — 0,17 с замість 25,7 с (`docs/02-plan.md`, спроба 4). Лишається лінійна вартість від кількості замін на кожен запит.
4. **Власний серіалізатор `render_json`.** Потрібен, щоб токен `1250.00` пройшов і у відповідь `/api/v1/` (Т13.5). Це код, якого могло б не бути; захист — Т5.5, Т5.7, Т13.5.
5. **Один процес застосунку.** Масштабування на кілька екземплярів не заважає нічого в коді (стану в памʼяті немає, ідемпотентність у базі), але compose і README описують один.
6. **Аномалія `inconsistent_clock_checks` за читанням Б не є дефектом таймера** (розділ 5.1; розділ 8, п. 6 специфікації). Вердикт критика додає другий випадок під тією самою умовою: два різні ненульові зсуви — так виглядає `power_on`, який ще не дійшов. Одна аномалія ці випадки не розрізняє. План лишив одну аномалію і дав їй текст для сторінки, кандидат лишив читання А; архітектура лише передає аномалію на сторінку.
7. **`LoopGuard` перевіряє лише сховище** (доопрацьовано за дефектом 2). Обробник, який порушить правило розділу 9.2 і викличе в `async def` чисту функцію ядра (наприклад, `compute_race` на вже завантажених даних), блокуватиме цикл подій обчисленням, і жодна перевірка цього не зловить. Ризик малий: обробник має рівно вигляд із розділу 9.2, дані без сховища взяти нізвідки, а ревʼю (етап 6) бачить обробники одним екраном.
8. **Розбір чисел власним кодом** (`core/numbers.py`, доопрацьовано за дефектом 1). Порядок числа визначається з тексту токена, а не стандартною функцією; помилка тут дала б хибну межу Р-8 або хибну рівність Р-11. Захист — тести плану Т4.20, Т4.21, Т6.4, Т6.8, Т7.19, Т8.11, Т8.12.

---

## 12. Розбіжності

З планом і специфікацією технологій діаграми не розходяться: назви таблиць, полів, статусів, підстав годинника, аномалій і функцій узято звідти. Нижче — що архітектура додає (1–4, 6–7) і одне свідоме відхилення від плану (5).

1. **Модуль `pigeon/core/model.py`** — у розкладі папок специфікації технологій (розділ 4) його немає. Він потрібен, щоб `storage` і `core` мали спільні типи без залежності `storage → ingest`.
2. **ADR-4, `REPEATABLE READ READ ONLY` для читання** — у плані рівень ізоляції не названо. Це не змінює жодного тесту плану.
3. **`speed_token` і `render_json`** — план називає лише `to_protocol` як «єдине місце округлення». `speed_token` — та сама функція, винесена окремо, щоб `/api/v1/races/{race_id}` віддавав «той самий токен, що в протоколі» (крок 13) без другого округлення.
4. **Частковий індекс `timer_events_race_id`** — план просить «індекс за `race_id`»; частковий (`WHERE type = 'arrival'`) — уточнення, а не відхилення.
5. **`GET /api/v1/races/{race_id}` читає через `load_race_context`, а не `load_all`** (неблокувальне зауваження 4 вердикту). План каже, що три адреси `/api/v1/` читають усі таблиці (`load_all`, крок 13). Для деталей одних перегонів архітектура бере той самий завантажувач, що й `GET /races/{race_id}/results`. Причина: протокол і сторінка перегонів отримують результат одним і тим самим шляхом — завантаження, `compute_race`, `speed_token`, — тож Т13.5 («одне джерело правди») перевіряє однаковий код, а не два різні завантаження. Результат той самий, бо `compute_race` бере з `load_all` лише ті самі події. `GET /api/v1/races` і `GET /api/v1/birds` читають через `load_all`, як у плані. Виконавець іде за цим розділом.
6. **Модулі `pigeon/service.py` і `pigeon/core/numbers.py`, обгортка `LoopGuard` і тест `tests/http/test_event_loop_guard.py`** (доопрацьовано за дефектами 1 і 2). Специфікацію технологій (розділ 4) доповнено тими самими назвами. Тест у плані не має номера; номер дає `planner`, а до того тест обовʼязковий за цим розділом.
7. **`race_distances.meters` з `CHECK` на граматику JSON-числа** — план вимагає лише текстове поле (крок 7, пункт 6). Обмеження не відхиляє жодного значення, яке пропускає `normalize` (воно пише в колонку лише `NumberToken`), і ловить помилку виконавця, який запише туди щось інше.

---

## 13. Перевірка діаграм

Кожен блок `mermaid` цього файлу витягнуто скриптом у окремий файл у `/tmp` і відтворено командою `mmdc -i <файл>.mmd -o <файл>.svg` (mermaid-cli 11.16.0). Результат першої перевірки записано в `docs/03-arch-debate.md` разом із вихідною пропозицією. Контрольний прогін із навмисно зіпсованою діаграмою дає ненульовий код виходу, тож перевірка здатна впасти.

Доопрацювання 2026-12-11: змінено діаграми компонентів, послідовностей 4.1 і 4.2, стану годинника 5.1, стану птаха 5.2, класів, активності й ERD. Усі десять блоків файлу знову відтворено `mmdc`: див. результат нижче.

Схему розділу 9.4 застосовано до PostgreSQL 18.7 (`postgres:18.7-trixie`) двічі поспіль; результат — теж нижче.

Спроба 4 (2026-12-11): змінено послідовності 4.1 і 4.2, діаграму класів, активність і ERD. Усі 10 блоків знову відтворено `mmdc` 11.16.0: код виходу 0, SVG без «Syntax error»; нові підписи (`body_too_large`, `RingIndex`, `is_identifier`, `MAX_METERS_TOKEN`, «до 100 символів») є в SVG. Послідовність 4.1 переглянуто як PNG. Схема 9.4 змінилася лише коментарем.

**[вимір] 2026-12-11.**

- `mmdc` 11.16.0: усі 10 блоків — код виходу 0, SVG без «Syntax error». Ключові нові підписи (`LoopGuard`, `run_in_threadpool`, `SET TRANSACTION`, `Mapping<str, str>`, «токен JSON-числа») є в SVG. Діаграми компонентів і стану годинника переглянуто як PNG; у діаграмі 5.1 перехід `K → K` перенесено в примітку, бо його підпис накладався на сусідній.
- Схема 9.4, PostgreSQL 18.7: обидва застосування без помилок (друге — лише `NOTICE … already exists, skipping`). У `race_distances.meters` записано і прочитано без змін `467263.0263022822`, `100000.1234567`, `1e5`, `1e400`, `1e999999999`, `-5`, `0.1234567890123456789012345678901234567890`. Обмеження `CHECK` відхиляє `100000,5`, `1e`, `+5`, `01`, `.5`, `NaN`.

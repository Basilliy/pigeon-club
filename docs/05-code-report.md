STATUS: DONE

Виконано всі 14 кроків плану. Підсумкова перевірка (розділ нижче) зелена; крок 14 виконано в запуску 10. У запуску 11 виконано доопрацювання за ревʼю коду (розділ «Доопрацювання за ревʼю коду»: В4-1 … В4-11, 428 тестів, підсумкова перевірка після доопрацювання — у кінці звіту). Чисел для розділів README про облік часу і про роботу з агентами тут немає: їх вносить оркестратор.

## Змінені файли

| Шлях | Зміст |
|---|---|
| `Dockerfile`, `.dockerignore` | цілі `runtime` і `test` за специфікацією, розділ 5; `.dockerignore` не пускає в контекст `.git`, `.claude`, `docs`, `scratch` |
| `compose.yaml` | `db`, `app`, профіль `test` (`test-db` на tmpfs, `tests`); перевірки готовності за специфікацією, розділ 3, п. 12 |
| `requirements.txt`, `requirements-test.txt` | точні версії зі специфікації, розділ 2.9, без змін |
| `pyproject.toml` | pytest (маркери, `--import-mode=importlib`, без кешу), mypy (`strict`, м'якше для `tests`), ruff (правила, `TID251` на `psycopg2`) |
| `pigeon/ruff.toml` | `extend` від `pyproject.toml`; заборона імпорту `simulator` і `psycopg2` |
| `pigeon/storage.py` | `Storage` (протокол, поки лише `ping`), `PostgresStorage`, `LoopGuard`, `StorageUnavailable`, `StorageCalledOnEventLoop`, `open_pool`, `apply_schema` |
| `pigeon/service.py` | `ServiceResponse`, `health` |
| `pigeon/web.py` | `create_app(storage)`: `GET /healthz` тонким `async def` + `run_in_threadpool`, JSON-тіла для 404, 405, 503, 500 |
| `pigeon/__main__.py` | `main()`: налаштування, очікування бази до 60 с, схема, пул, uvicorn; коди `config_error`, `db_unreachable`, `schema_error` |
| `pigeon/schema.sql` | поки лише коментар: таблиці додає крок 7 |
| `scripts/test.sh` | ruff, mypy, pytest у контейнері `tests`; прибирає `test-db` |
| `tests/conftest.py` | фікстури `serve` (uvicorn у потоці, справжній HTTP) і `pg_storage` (справжня `test-db`) |
| `tests/http/test_healthz.py` | Т1.1, Т1.2, Т1.3, Т1.4 |
| `tests/http/test_event_loop_guard.py` | Т1.5, Т1.6 (перелік `REQUESTS` росте з кроками) |
| `pigeon/ingest.py` | (крок 6) `normalize(body: bytes) -> Normalized \| Invalid`: UTF-8, JSON з `NumberToken`, правила за типами, попередження |
| `pigeon/core/__init__.py`, `model.py`, `moments.py`, `clock.py` | (крок 2) типи `TimerEvent`, `Known`, `Unknown`; межі моменту Р-3; `true_time` |
| `tests/support.py`, `tests/core/test_clock.py` | (крок 2) переведення рядка часу в мікросекунди, будівники подій; Т2.1 … Т2.19 і два допоміжні тести |
| `pigeon/core/rings.py`, `pigeon/core/model.py` | (крок 3) `class_of`, `same_bird`; тип `RingReplacement` |
| `tests/core/test_rings.py` | (крок 3) Т3.1 … Т3.8 і три допоміжні тести |
| `pigeon/core/race.py`, `pigeon/core/numbers.py`, `pigeon/core/model.py`, `pigeon/core/clock.py` | (крок 4) `compute_race`, `meters_value`; типи `Entry`, `Race`, `EntryResult`, `Anomaly`, `RaceOutcome`; з `clock.py` винесено `segment_checks` |
| `tests/fixtures/fa.jsonl`, `tests/support.py` | (крок 4) Ф-А дослівно з Додатка А плану (36 подій); завантажувач `load_fa` у типи ядра, будівники `make_race`, `arrival` |
| `tests/core/test_race.py`, `tests/core/test_numbers.py` | (крок 4) Т4.1 … Т4.21 і додаткові; `meters_value` напряму |
| `pigeon/core/protocol.py`, `tests/core/test_protocol.py` | (крок 5) `speed_token`, `render_json`, `Token`, `to_protocol`; Т5.1 … Т5.8 і допоміжні |
| `pigeon/schema.sql` | (крок 7) шість таблиць за архітектурою, розділ 9.4, дослівно |
| `pigeon/storage.py` | (крок 7) `AppendResult`, `ConflictRow`, `Storage.append` і `list_conflicts`; `PostgresStorage.append` (`INSERT ... ON CONFLICT DO NOTHING RETURNING`, порівняння вмісту, запис конфлікту в одній транзакції), `LoopGuard` для нових методів |
| `pigeon/service.py`, `pigeon/web.py` | (крок 7) `ingest_event`, `conflicts`; маршрути `POST /events`, `GET /api/v1/conflicts` тонкими `async def` |
| `pigeon/core/numbers.py`, `pigeon/core/model.py` | (крок 7) `number_key` (рівність метрів за значенням), `content_of` (вміст події за Р-11) |
| `tests/http/test_events.py` | (крок 7) Т7.1 … Т7.19 і додаткові: журнал, одна транзакція `race`, великий `race`, одночасні однакові `race`, відкат `race` |
| `tests/fakes.py`, `tests/conftest.py` | (крок 7) підставні сховища (`DownStorage`, `BrokenStorage`, `SpyStorage`) в одному місці; `pg_storage` створює схему й очищає таблиці (`refusing_to_clean_non_test_db`); фікстура `db` |
| `tests/http/test_event_loop_guard.py`, `tests/http/test_healthz.py` | (крок 7) Т7.20: у `REQUESTS` додано `POST /events` і `GET /api/v1/conflicts`; шпигун і `DownStorage` винесено в `tests/fakes.py` |
| `tests/core/test_numbers.py`, `tests/core/test_model.py` | (крок 7) `number_key`, `content_of` |
| `pigeon/core/model.py`, `pigeon/storage.py` | (крок 8) тип `RaceContext`; `Storage.load_race_context`, `PostgresStorage.load_race_context` (одна транзакція `REPEATABLE READ READ ONLY`), `LoopGuard` для нього |
| `pigeon/service.py`, `pigeon/web.py` | (крок 8) `race_results`; маршрут `GET /races/{race_id}/results` тонким `async def` |
| `tests/http/test_results.py` | (крок 8) Т8.1 … Т8.12 і додаткові: вся Ф-А через HTTP, `race_id` зі скісною рискою, один знімок читання |
| `tests/http/test_event_loop_guard.py`, `tests/fakes.py` | (крок 8) Т8.13: у `REQUESTS` додано п'яте поле (очікуваний текст) і запит `GET /races/R1/results`; у підставних сховищах — `load_race_context` |
| `tests/http/test_scenario.py` | (крок 9) Т9.1 … Т9.6: Ф-А через HTTP у порядку файлу, 20 перестановок із повторами, вісім відправників, запізніла подія, невідомі перегони, новий пул на тій самій базі |
| `compose.yaml` | (крок 10) іменований том `pgdata:/var/lib/postgresql` для `db`; `APP_URL` у `tests` |
| `scripts/check-persistence.sh` | (крок 10) `down` → `up db app` → `persist-write` → `down` → `up db app` → `persist-read`; без `down -v` |
| `tests/persistence/test_persistence.py` | (крок 10) групи `persist_write` і `persist_read` до працюючого `app` за `APP_URL` |
| `README.md`, `docs/MISSING.md` | запуск і тести; перелік кроків 2 … 14 як незроблених (Р-13) |
| `simulator/__init__.py`, `simulator/generator.py`, `simulator/sender.py`, `simulator/__main__.py`, `simulator/ruff.toml` | (крок 11) генератор подій із «правди» і порядок циклу; надсилання з повторами і самоперевірка; режими `run`, `once`, `verify`; ruff забороняє імпорт `pigeon` |
| `simulator/season.json` | (крок 11) Ф-С: Додаток Б.2 плану дослівно, поля `expected_results` і `expected_notes` дослівно з Б.3 (зібрано з тексту плану, не згенеровано кодом) |
| `Dockerfile`, `compose.yaml`, `pyproject.toml` | (крок 11) `COPY simulator/`; сервіс `simulator`; `simulator` у `files` mypy |
| `scripts/check-simulator.sh` | (крок 11) `up -d --wait --build db app`, `run --rm -e SIM_INTERVAL_MS=0 simulator once`; код виходу — код симулятора |
| `tests/simulator/test_generator.py`, `test_sender.py`, `test_season_through_app.py`, `tests/fakes.py` | (крок 11) Т11.1 … Т11.14 і додаткові; `ScriptedServer` — справжній HTTP-сервер зі сценарієм відповідей |
| `README.md`, `docs/MISSING.md` | (крок 11) розділ про симулятор; рядок кроку 11 прибрано |
| `scripts/check-platforms.sh` | (крок 12) образи (compose і `FROM`) у списку дозволених, обидві платформи в маніфесті, завантаження без входу, збирання для кожної платформи окремо, пошук зовнішніх адрес; `--self-test` (Т12.1, Т12.6, Т12.7); коди 0, 1, 2 |
| `README.md`, `docs/MISSING.md` | (крок 12) розділ «Дві архітектури і образи» з таблицею «перевірено запуском»; рядок кроку 12 прибрано, додано перелік «не перевірено» |
| `pigeon/core/model.py` | (крок 13) типи `SeasonContext`, `BirdStart`, `BirdRow` |
| `pigeon/core/season.py` | (крок 13) `season_reliability`: птах = клас кілець із записом у `entries`, старт, три стани, `always_lost`, порядок за точним дробом |
| `pigeon/core/protocol.py` | (крок 13) `ranked(outcome)`: єдине місце сортування записів `finished`; `to_protocol` бере порядок звідти, `/api/v1/races/{id}` теж |
| `pigeon/storage.py` | (крок 13) `Storage.load_all`, `PostgresStorage.load_all` (одна транзакція `REPEATABLE READ READ ONLY`), `LoopGuard.load_all` |
| `pigeon/service.py` | (крок 13) `birds`, `races_list`, `race_detail`; запис часу `РРРР-ММ-ДДTгг:хх:ссZ`, `flight_seconds` з цілих мікросекунд |
| `pigeon/web.py` | (крок 13) маршрути `GET /api/v1/birds`, `GET /api/v1/races`, `GET /api/v1/races/{race_id:path}`, `GET /` (файл сторінки читається один раз у `create_app`) |
| `pigeon/static/index.html` | (крок 13) сторінка: один файл з CSS і JavaScript, без зовнішніх ресурсів; значення з сервера вставляються лише через `textContent` |
| `tests/core/test_season.py` | (крок 13) Т13.1 … Т13.3 і допоміжні |
| `tests/http/test_api.py` | (крок 13) Т13.4 … Т13.9 і допоміжні |
| `tests/http/test_event_loop_guard.py`, `tests/fakes.py` | (крок 13) Т13.10: у `REQUESTS` додано три запити; `load_all` у підставних сховищах |
| `tests/support.py` | (крок 13) `core_events` (події протоколу в типи ядра через `normalize`), `SEASON_BIRDS` (таблиця Т13.1) |
| `README.md`, `docs/MISSING.md` | (крок 13) розділ «Суперечка…» з адресами і правилами; рядок кроку 13 прибрано |
| `scripts/check-clean-clone.sh` | (крок 14) відмова на нечистому дереві (код 1, `незакомічені зміни`); клон `HEAD` у тимчасову папку; `up -d --wait`, `test.sh`, `check-simulator.sh` під назвою проєкту `pigeon-clean-clone` і `APP_PORT=18080`; `down -v` і видалення папки на будь-якому виході |
| `README.md` | (крок 14) десять розділів у порядку плану; розділ про роботу з агентами — заголовок і одне речення «Див. `docs/worklog.md`» |
| `docs/ASSUMPTIONS.md` | (крок 14) 25 рядків `A-1` … `A-25`, дев'ять рядків `Р-3` … `Р-11`, два рядки кроків 5 і 6 |
| `docs/MISSING.md` | (крок 14) без кроків плану; «Не робимо» за планом; перелік «не перевірено» |
| `pigeon/core/numbers.py`, `pigeon/ingest.py`, `pigeon/core/race.py`, `pigeon/core/rings.py`, `pigeon/core/season.py`, `pigeon/core/moments.py`, `pigeon/service.py`, `pigeon/web.py` | (запуск 11, В4-1 … В4-9) межа запису метрів, одне перетворення на перегони, `RingIndex`, пошук заходів за кільцем, межа тіла 1 048 576 байт, `is_identifier`, порядок перегонів за моментом, `format_moment` |
| `tests/…` | (запуск 11) Т4.22 … Т4.25, Т6.9, Т6.10, Т7.21, Т7.22, Т8.14, Т13.11, Т13.12 і додаткові |
| `README.md`, `docs/ASSUMPTIONS.md`, `docs/MISSING.md`, `.gitignore` | (запуск 11, В4-10, В4-11) розділ «Хто має доступ», межі входу, вартість читання; `__pycache__/` і `*.pyc` у `.gitignore`, файл `.pyc` прибрано з індексу |

## Кроки

### Крок 1. Каркас: тести однією командою, `db` і `app` у compose, `/healthz` — виконано

Команда червоного запуску: `docker compose --profile test run --rm --build tests pytest`. Тести написано до коду.

**Червоний запуск 1** (нічого з `pigeon` ще немає, лише `pigeon/__init__.py`):

```
ImportError while loading conftest '/srv/tests/conftest.py'.
E   ModuleNotFoundError: No module named 'pigeon.storage'
```

Цей стан не доводить, що тест іде через HTTP. Тому додано каркас без поведінки (`create_app` повертає порожній `Starlette()`, `LoopGuard` лише передає виклик далі, `__main__.py` немає) і повторено запуск.

**Червоний запуск 2** (каркас без поведінки, справжній HTTP, справжня `test-db`): `6 failed in 1.02s`:

```
T1.1  assert 404 == 200          (GET /healthz до справжнього сервера в потоці)
T1.2  assert 404 == 503
T1.3  'config_error' not in "No module named pigeon.__main__; 'pigeon' is a package and cannot be directly executed"
T1.4  assert 'text/plain; charset=utf-8' == 'application/json'
T1.5  Failed: DID NOT RAISE StorageCalledOnEventLoop
T1.6  assert 404 == 200
```

Відступ від плану: план каже, що Т1.1 до реалізації падає «з відмовою зʼєднання, бо процесу застосунку немає». У моїй схемі сервер піднімає фікстура в потоці тесту (специфікація, розділ 3, п. 8), тож відмови зʼєднання не буває; червоний стан Т1.1 — 404 від справжнього сервера без маршруту. Те, що план хотів довести (тест ходить через HTTP), доведено так само.

**Контрольні прогони Т1.6** (вимога плану; обидві зміни скасовано, файли після прогонів збігаються з робочими за `diff`):

```
А. обробник healthz викликає service.health(guarded) прямо, без run_in_threadpool:
   assert 500 == 200            -> 1 failed, 1 passed (T1.6 червоний; T1.5 зелений)
Б. до А додано: LoopGuard.ping лише передає виклик далі:
   AssertionError: [('ping', True)]   (шпигун бачить цикл подій)
                                -> 2 failed (T1.5 і T1.6 червоні)
```

Прогін Б доводить, що частина «б» не залежить від `LoopGuard`: відповідь була 200, а тест упав на записі шпигуна.

**Зелений запуск** (`./scripts/test.sh`, код виходу 0):

```
All checks passed!
Success: no issues found in 8 source files
collected 6 items
tests/http/test_event_loop_guard.py ..                                   [ 33%]
tests/http/test_healthz.py ....                                          [100%]
============================== 6 passed in 1.94s ===============================
```

Хеш коміту: `6b2bf87` (`Step 1: scaffold with db and app in compose, test.sh, /healthz`). Хеш записано окремим комітом одразу після нього: у сам коміт його покласти не можна без `--amend`.

Перевірка кроку з плану (пункт 7), виконано вручну; середовище з розділу «Що не перевірено» нижче:

| Перевірка | Результат |
|---|---|
| `./scripts/test.sh` | код 0 (вивід вище) |
| `docker compose up -d --wait` | код 0; `docker compose ps`: `db` і `app` `(healthy)` |
| `curl -fsS http://localhost:8080/healthz` | `{"status":"ok"}`, `content-type: application/json` |
| `curl /nope`, `curl -X POST /healthz` | 404 `{"error":"not_found"}`, 405 `{"error":"method_not_allowed"}` із заголовком `allow: HEAD, GET` |
| `docker compose down` | код 0 |

Додаткові перевірки «Гучного падіння» (пункт 5 плану), яких немає серед тестів Т1.x, виконано вручну:

| Ситуація | Фактично |
|---|---|
| Повторний старт на готовій схемі (`docker compose restart app`) | старт без помилок, `/healthz` 200 |
| Два процеси `app` стартують одночасно на одній базі | обидва `Application startup complete` |
| `db` зупинено під час роботи | `GET /healthz` за 5,0 с дає 503 `{"status":"unavailable"}`; процес `app` живий; журнал `WARNING storage_unavailable status=503`; після `docker compose start db` — знову 200 без перезапуску `app` |
| База недоступна під час старту (змінено лише ім'я бази в `DATABASE_URL`) | через 60 с `ERROR db_unreachable waited_s=60 …`, код 1; `docker compose up -d --wait` завершився кодом 1 (`container pigeon-club-app-1 exited (1)`) |
| `schema.sql` із помилкою | `ERROR schema_error error=syntax error at or near "THIS"`, код 1 |
| Немає `DATABASE_URL` | Т1.3 (зелений) |

Автоматичних тестів на `db_unreachable` і `schema_error` у плані немає, я їх не додавав: перевірка повільна (60 с) або потребує змінної середовища для шляху до схеми, якої специфікація не знає.

### Крок 2. Ядро: справжній час заходу — виконано

Команда червоного запуску: `docker compose --profile test run --rm --build --no-deps tests pytest tests/core` (ядру база не потрібна). Тести написано до коду.

**Червоний запуск** (заглушка `true_time` повертає `Unknown("not_implemented")`, тож тест падає на значенні, а не на відсутності функції):

```
E   AssertionError: assert Unknown(reason='not_implemented') == Known(moment=946686000000000, basis='first_segment', check_seq=None)
============================== 23 failed in 0.20s ==============================
```

Усі 23 тести кроку червоні. Окремого проміжного кроку «повернути `clock`», який план описує для Т2.1 → Т2.2, я не виконував: заглушка вже доводить, що тести перевіряють значення; повний код написано одразу за правилами пункту 1 кроку.

**Зелений запуск** (`./scripts/test.sh`, код виходу 0):

```
All checks passed!
Success: no issues found in 14 source files
collected 29 items
tests/core/test_clock.py .......................                         [ 79%]
tests/http/test_event_loop_guard.py ..                                   [ 86%]
tests/http/test_healthz.py ....                                          [100%]
============================== 29 passed in 1.99s ==============================
```

Тести кроку: Т2.1 … Т2.19 (Т2.17 — два тести: приклад із плану і краї діапазону Р-3 до мікросекунди; Т2.18 — 20 перестановок із фіксованим зерном для восьми випадків) плюс два тести вхідних умов пункту 5 кроку: подія з тим самим `seq`, що й захід, не є ні «перед», ні «після»; події інших типів і `clock_check` без полів не дають зсуву й не викликають винятку. Значення зсувів Т2.2, Т2.4, Т2.14 (833 611 800 с, −113 166 300 с, 833 611 810 с) перевіряються в самих тестах, а очікувані моменти порівнюються як цілі мікросекунди.

Перевірка кроку з плану (пункт 7): `./scripts/test.sh` → код 0, Т2.1 … Т2.18 зелені (Т2.19 також).

Хеш коміту: `1c3a66b` (`Step 2: core true_time for the real arrival time`). Хеш записано окремим комітом одразу після нього.

### Крок 3. Ядро: тотожність птаха (класи кілець) — виконано

Команда червоного запуску: `docker compose --profile test run --rm --build --no-deps tests pytest tests/core/test_rings.py`.

**Червоний запуск** (заглушка: `same_bird` повертає `False`, `class_of` — порожню множину):

```
E   AssertionError: assert False        (Т3.1: same_bird(CHAIN, A, C))
FAILED ... test_t3_1 ... test_t3_3 ... test_t3_4 ... test_t3_5 ... test_t3_6 ... test_t3_8 (і 3 допоміжні)
========================= 9 failed, 2 passed in 0.08s ==========================
```

Дві зелені відразу — Т3.2 і Т3.7: вони перевіряють відповідь «ні», яку заглушка дає завжди. Це очікувано (план: «найменший зелений код міг би завжди повертати „так“; Т3.2 це забороняє» — тут навпаки, Т3.2 і Т3.7 забороняють код, що завжди повертає «так»). Позитивні Т3.1, Т3.3 … Т3.6, Т3.8 червоні.

**Зелений запуск** (`./scripts/test.sh`, код виходу 0; ruff і mypy зелені):

```
collected 40 items
tests/core/test_clock.py .......................                         [ 57%]
tests/core/test_rings.py ...........                                     [ 85%]
tests/http/test_event_loop_guard.py ..                                   [ 90%]
tests/http/test_healthz.py ....                                          [100%]
============================== 40 passed in 2.10s ==============================
```

Тести кроку: Т3.1 … Т3.8 (весь файл з обмеженням часу 5 с на тест, `pytestmark`) і три допоміжні: кільце без замін дає клас із себе самого; дві окремі групи кілець не зливаються; список замін може бути одноразовим ітератором.

Хеш коміту: `48ea75d` (`Step 3: core ring classes (same_bird, class_of)`). Хеш записано окремим комітом одразу після нього.

### Крок 4. Ядро: результат перегонів — виконано

Команда червоного запуску: `docker compose --profile test run --rm --build --no-deps tests pytest tests/core/test_race.py tests/core/test_numbers.py`.

**Червоний запуск** (заглушка `compute_race` віддає кожному запису `no_arrival`, заглушка `meters_value` — `None`):

```
E   AssertionError: UA-26-0001
E   assert 'no_arrival' == 'finished'          (Т4.1/Т4.2)
E   AssertionError: assert 2 == 1               (Т4.7: дубль кільця не відкинуто)
E   AssertionError: assert (None, None, None) == ('TB', 9, 1250)   (Т4.10)
======================== 32 failed, 15 passed in 0.49s ========================
```

Пʼятнадцять зелених у червоному запуску: у `test_race.py` три (Т4.16 і тест Т4.18 «аномалії немає» — заглушка не дає ні заходів, ні аномалій; Т4.19 — заглушка постійна, тож порядок входу на неї не впливає, і властивість набуває змісту лише з реальним кодом), у `test_numbers.py` дванадцять перевірок відповіді `None` (нуль, відʼємні, поза межами), які заглушка проходить випадково. Позитивні сценарії (Т4.1 … Т4.15, Т4.17, Т4.18, Т4.20, Т4.21) червоні.

**Зелений запуск** (`./scripts/test.sh`, код виходу 0):

```
All checks passed!
Success: no issues found in 20 source files
collected 87 items
tests/core/test_clock.py .......................                         [ 26%]
tests/core/test_numbers.py ......................                        [ 51%]
tests/core/test_race.py .........................                        [ 80%]
tests/core/test_rings.py ...........                                     [ 93%]
tests/http/test_event_loop_guard.py ..                                   [ 95%]
tests/http/test_healthz.py ....                                          [100%]
============================== 87 passed in 2.57s ==============================
```

Перевірка тестів на зміст (мутації коду `race.py`, по одній, вручну в копії поза репозиторієм; файли репозиторію не змінювались): прибрано фільтр `race_id` → 3 тести червоні; прибрано захист «кільце іншого запису не забирається» → 1; `>` на `>=` у порівнянні з випуском → 4; сортування без `timer_id` → 1; `doubtful` завжди так → 1; `seq` «більший» на «інший» → 2.

Тести кроку: Т4.1 … Т4.21 (Т4.10, Т4.15, Т4.18 мають по кілька тестів: рівні моменти — менший `timer_id`, далі менший `seq`; невідомий захід того самого таймера з меншим `seq` дає `doubtful`; відсутність аномалії для рівних зсувів і для заходу з іншим `race_id`; одна аномалія на сегмент і сегмент без `power_on`), плюс 22 тести `meters_value` (граматика запису числа, межі Р-8, число зі 100 000 знаків після коми за вкладення в 5 с, 5000 девʼяток). Т4.19: 200 перестановок із зерном 0 … 199, зерно виводиться при падінні. Вхід Ф-А — `tests/fixtures/fa.jsonl`, 36 подій (3 `race`, 19 `arrival`, 7 `power_on`, 5 `clock_check`, 2 `ring_replaced` — збігається з Додатком А).

Хеш коміту: `447cda9` (`Step 4: core compute_race for the result of a race`). Хеш записано окремим комітом одразу після нього.

### Крок 5. Ядро: відповідь протоколу — виконано

Команда червоного запуску: `docker compose --profile test run --rm --build --no-deps tests pytest tests/core/test_protocol.py`.

**Червоний запуск** (заглушка: `to_protocol` повертає `"[]"`, `speed_token` — `"0.00"`):

```
FAILED test_t5_1_r1_from_f_a ... test_t5_2_rounding[...] (5) ... test_t5_3 ... test_t5_4 ... test_t5_5 ... test_t5_7 ... test_t5_8 (2) ... test_speed_token_... (6)
========================= 19 failed, 2 passed in 0.17s =========================
```

Дві зелені: Т5.6 (порожній масив — те, що віддає заглушка) і один випадок `speed_token` (`1/201` → `0.00`). Решта червоні на значенні (наприклад, очікуваний список із девʼяти елементів, отримано порожній).

**Зелений запуск** (`./scripts/test.sh`, код виходу 0):

```
All checks passed!
Success: no issues found in 22 source files
collected 108 items
tests/core/test_clock.py .......................                         [ 21%]
tests/core/test_numbers.py ......................                        [ 41%]
tests/core/test_protocol.py .....................                        [ 61%]
tests/core/test_race.py .........................                        [ 84%]
tests/core/test_rings.py ...........                                     [ 94%]
tests/http/test_event_loop_guard.py ..                                   [ 96%]
tests/http/test_healthz.py ....                                          [100%]
============================= 108 passed in 2.74s ==============================
```

Перевірка тестів на зміст (мутації `protocol.py` у копії поза репозиторієм): сортування за округленим значенням → 1 тест червоний (Т5.4); округлення без половини (`floor` без `+1/2`) → 10; швидкість через `float` → 7; зворотний порядок кілець за рівної швидкості → 1.

Тести кроку: Т5.1 (R1, а також R2 і R3 з Ф-А), Т5.2 (п'ять рядків таблиці, параметризовано), Т5.3 … Т5.8 (Т5.8 — два тести: Т4.20 і межі Т4.21) і сім випадків `speed_token` напряму (половина сотої вгору, 1/201, `6000000.00`, `1234.56`). Токени швидкості порівнюються як сирий текст (розбір JSON із `parse_float=str`), а формат `[0-9]+\.[0-9]{2}` без лапок перевіряє Т5.5 за сирим текстом відповіді. Т5.1 … Т5.7 з перевірки кроку плану — усі зелені.

Хеш коміту: `e9b51c5` (`Step 5: core to_protocol, the one place of sorting and rounding`). Хеш записано окремим комітом одразу після нього.

### Крок 6. Приймання: розбір і нормалізація події — виконано

Команда червоного запуску: `docker compose --profile test run --rm --build --no-deps tests pytest tests/ingest` (базі не потрібна). Тести написано до коду.

**Червоний запуск** (заглушка `normalize` повертає `Invalid("not_implemented")`; типи `Normalized`, `Invalid`, `NumberToken` уже існували, щоб тести імпортувалися):

```
E       AssertionError: Invalid(reason='not_implemented')
E       assert False
E        +  where False = isinstance(Invalid(reason='not_implemented'), Normalized)
============================= 112 failed in 1.14s ==============================
```

Усі 112 тестів червоні, зокрема негативні: вони порівнюють код причини, а не лише «відмова».

**Зелений запуск** (`./scripts/test.sh`, код виходу 0). Перший зелений прогін мав один червоний тест (Т6.4): `integer_text` повертав сам `NumberToken`, а перевірка ідентифікатора вимагає звичайного `str`; виправлено в `integer_text` (`str(token)`).

```
All checks passed!
Success: no issues found in 24 source files
collected 248 items
tests/core/test_numbers.py ............................................. [ 27%]
tests/ingest/test_normalize.py ......................................... [ 71%]
============================= 248 passed in 2.68s ==============================
```

Тести кроку (`tests/ingest/test_normalize.py`, 112 запусків): Т6.1; Т6.2; Т6.3 (вісім рядків таблиці плану і ще два: зсув `-02:30`, `.000000Z`); Т6.4; Т6.5 (з доповненням: два однакові попередження про усічення в `clock` і `true_time` повертаються один раз); Т6.6; Т6.8 (десять токенів із плану і ще чотири: `1E+5`, `0`, `-0.0`, `-5`; кожен із обмеженням 5 с); Т6.7 (81 випадок: усі рядки таблиці плану і додаткові: `NaN`, `Infinity`, BOM, вкладеність 100000 рівнів, 24:00, `+24:00`, `+0300`, `Z\n`, цифри іншого письма, 29 лютого не високосного року, крайні роки зі зсувом, `seq` на 6000 цифр, `entries` із порожнім `ring` тощо); сирий текст зберігається без змін. Для чистих функцій чисел додано в `tests/core/test_numbers.py`: `token_to_int` (21 випадок) і `integer_text` (7).

Перевірка тестів на зміст (мутації коду по одній, файли відновлено й порівняно за `cmp`): `parse_int=int` → 41 червоний; булеве як числовий ідентифікатор → 1; `match` замість `fullmatch` у часі → 4; зворотний знак зсуву зони → 4; `\d` замість `[0-9]` → 1; без `RecursionError` → 1; м'яке декодування UTF-8 → 1; `NaN` дозволено → 3; метри через `float` → 11; відхилення `power_on` через `clock` → 2; `scale < -1` у `token_to_int` → 3. Мутація «`isinstance(value, str)` замість `type(value) is str` у `parse_moment`» не ловиться тестом, бо `NumberToken` у будь-якому разі не збігається з регулярним виразом часу: еквівалентна.

Перевірка кроку з плану (пункт 7): `./scripts/test.sh` → код 0, Т6.1 … Т6.8 зелені.

Хеш коміту: `8065cd4` (`Step 6: acceptance, normalize of an event`). Хеш записано окремим комітом одразу після нього.

### Крок 7. Сховище подій і `POST /events` — виконано

Команда червоного запуску: `docker compose --profile test run --rm --build tests pytest tests/http` (і `tests/core/test_model.py tests/core/test_numbers.py` для чистих функцій). Тести написано до коду.

**Підготовка червоного стану.** Спершу додано лише те, без чого тести не імпортуються і не стартують: типи `AppendResult` і `ConflictRow`, нові методи протоколу `Storage` (у `PostgresStorage` вони кидають `NotImplementedError`), `schema.sql` (це опис таблиць, поведінки в ньому немає: без нього фікстура `pg_storage` не могла б очистити таблиці), заглушки `number_key` і `content_of`. Маршрутів немає.

**Червоний запуск** (`tests/http`):

```
tests/http/test_events.py: assert 404 == 200 ({"error":"not_found"})   (Т7.1, Т7.2 … Т7.8, Т7.10 … Т7.14, Т7.16, Т7.18, Т7.19 і додаткові)
AssertionError: (b'', '{"error":"not_found"}') / assert 404 == 400      (Т7.9: перший же випадок таблиці Т6.7)
assert 404 == 503                                                       (Т7.17)
test_event_loop_guard.py [POST-/events-…-200], [GET-/api/v1/conflicts-None-200]   (Т7.20: 404, шпигун без викликів)
========================= 27 failed, 6 passed in 9.05s =========================
```

Шість зелених — Т1.1 … Т1.6 попередніх кроків (їхні підставні сховища тепер у `tests/fakes.py`). Червоний стан Т7.1 такий, як у плані: 404, бо маршруту немає. Чисті функції: `20 failed, 50 passed` (`NotImplementedError` у `number_key` і `content_of`).

**Зелений запуск** (`./scripts/test.sh`, код виходу 0). Перший прогін був зелений одразу; щоб це не було випадковістю, зроблено мутації (нижче).

```
All checks passed!
Success: no issues found in 27 source files
collected 296 items
tests/core/test_model.py .....
tests/core/test_numbers.py ....................................... (65)
tests/http/test_event_loop_guard.py ....
tests/http/test_events.py ..........................
============================= 296 passed in 12.77s =============================
```

Перевірка тестів на зміст (мутації по одній; файли відновлено й порівняно за `diff`; після кожної мутації схемної `test-db` зупинено, бо схема створюється лише раз):

| Мутація | Червоні тести |
|---|---|
| порівняння вмісту повтору замінено на «завжди повтор» | Т7.4 |
| конфлікт не записується в `event_conflicts` | Т7.4 |
| записи `race` читаються не за `position` | Т7.5 |
| «спершу прочитати, потім вставити» (з паузою 50 мс) | Т7.10, Т7.11; Т7.2 і Т7.15 зелені, як план і попереджає |
| обробник викликає сервіс без `run_in_threadpool` | Т7.20 і усі HTTP-тести (500) |
| обробник викликає сервіс зі сховищем без `LoopGuard` | Т7.20 (частина «б», не залежить від `LoopGuard`) |
| `race_distances.meters` — `numeric(18,6)` | Т7.19 (500 на токені `1e400`) |

Мутація «без `conn.transaction()`» нічого не змінила: пул і так обертає блок `with pool.connection()` у транзакцію з `COMMIT` на виході, тож явний `conn.transaction()` лише робить межу видимою. Окремий тест відкоту (`test_a_failed_race_leaves_nothing_behind`) каже, що рядок `races` зникає, коли падає вставка відстаней.

Тести кроку: Т7.1 … Т7.19 (Т7.8 — два запуски; Т7.9 — один тест, що проходить усю таблицю Т6.7 з `tests/ingest/test_normalize.py` (110 тіл), а наприкінці перевіряє, що всі таблиці порожні), Т7.20, і додаткові: журнал (`event_conflict`, `event_invalid`, `event_warning`), `race` у трьох таблицях, відкат `race`, тіло понад 400 КБ (20 000 записів), вісім одночасних однакових `race`, порожній `GET /api/v1/conflicts`. Для чистих функцій: `number_key` (рівність за значенням: `1e5`, `100000`, `100000.0`, нулі, показник степеня на 6000 цифр; різниця: `100000.1234567` і `100000.123457`, знак, порядок) і `content_of` (порядок `entries` значущий, порядок ключів `distances_m` ні).

Перевірка кроку з плану (пункт 7), виконано вручну на піднятому compose (середовище з розділу «Що не перевірено» нижче):

| Перевірка | Результат |
|---|---|
| `./scripts/test.sh` | код 0 |
| `docker compose up -d --build --wait` | код 0; `db` і `app` `(healthy)` |
| `curl -X POST /events -d '{"type":"ring_replaced","old_ring":"CHK-A","new_ring":"CHK-B"}'` | `{"status":"accepted"}`; вдруге `{"status":"duplicate"}` |
| `curl -w '%{http_code}' -X POST /events -d '{'` | `400` |
| `docker compose stop db`, перша команда | `{"status":"unavailable"} 503` |
| `docker compose start db`, перша команда | 200 з першої спроби, `app` не перезапускався |
| `arrival` без `race_id` і `ring`, потім `power_on` з тим самим ключем | `accepted` з двома попередженнями; `conflict`; `GET /api/v1/conflicts` показує відхилену подію; журнал: `event_warning`, `event_conflict status=200 kind=timer_event key=T1#1` |
| `docker compose down -v` | код 0 |

Хеш коміту: `af58d4b` (`Step 7: event storage and POST /events`). Звіт і хеш записано окремим комітом після нього.

### Крок 8. `GET /races/{race_id}/results` — виконано

Команда червоного запуску: `docker compose --profile test run --rm --build tests pytest tests/http`. Тести написано до коду.

**Підготовка червоного стану.** Додано лише те, без чого тести імпортуються: тип `RaceContext`, метод `load_race_context` у протоколі `Storage`, `LoopGuard` і підставних сховищах (у `PostgresStorage` він кидає `NotImplementedError`). Маршруту немає. Запит `GET /races/R1/results` додано в `REQUESTS` до написання маршруту (Р-14, Т8.13), разом із перевіркою тіла відповіді: без неї 404 «немає маршруту» і 404 «немає перегонів» не відрізнити за кодом.

**Червоний запуск** (`tests/http`):

```
AssertionError: {"error":"not_found"} / assert 404 == 200      (Т8.1, Т8.3 … Т8.8, Т8.10 … Т8.12, вся Ф-А, скісна риска)
assert '{"error":"not_found"}' == '{"error":"race_not_found"}'  (Т8.2, Т8.13: тіло не те, жодного запису шпигуна)
assert 404 == 503 / 404 == 500                                  (Т8.9)
========================= 16 failed, 34 passed in 16.66s =========================
```

Тест додаткового знімка (`test_the_context_is_one_snapshot…`) у цьому запуску ще не існував: його написано разом із кодом (див. мутацію 1 нижче).

**Зелений запуск** (`./scripts/test.sh`, код виходу 0):

```
All checks passed!
Success: no issues found in 29 source files
tests/http/test_event_loop_guard.py .....
tests/http/test_results.py ................
============================= 313 passed in 18.06s =============================
```

Перевірка тестів на зміст (мутації по одній; файли відновлено й порівняно за `diff`):

| Мутація | Червоні тести |
|---|---|
| прибрано `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY` | `test_the_context_is_one_snapshot…` (запис, що закомічено посеред читання, потрапляє в контекст) |
| події годинника вибираються за `race_id` (а не за таймерами заходів) | Т8.5, Т8.10, вся Ф-А |
| заміни кілець не читаються | вся Ф-А (`UA-26-0008`) |
| обробник викликає сервіс без `run_in_threadpool` | Т8.13 і 15 із 16 тестів `test_results.py` (500) |

Т8.13 у червоному стані падає на тілі, у зеленому бачить запис шпигуна `("load_race_context", False)`.

Тести кроку: Т8.1 … Т8.12 (Т8.6 — два запуски: `R 1` і кирилична `Р-1`), Т8.13 (рядок у `REQUESTS`) і додаткові: уся Ф-А через HTTP (очікуване `expected` Додатка А для `R1`, `R2`, `R3`), `race_id` зі скісною рискою (`2026/6`), один знімок читання разом із поверненням зʼєднання в пул у стані `read committed`. Т8.4: захід до `race` дає 404, після `race` — відповідь. Т8.9 перевіряє, що ні 503, ні 500 не мають тіла-масиву.

Перевірка кроку з плану (пункт 7), виконано вручну на піднятому compose (середовище з розділу «Що не перевірено» нижче):

| Перевірка | Результат |
|---|---|
| `./scripts/test.sh` | код 0 |
| `docker compose up -d --build --wait` | код 0; `db` і `app` `(healthy)` |
| `curl -s -o /dev/null -w '%{http_code}' …/races/NOPE/results` | `404`, тіло `{"error":"race_not_found"}` |
| вся Ф-А через `curl -X POST` по рядку, потім `GET /races/R1/results` | 200, `application/json`, дев'ять результатів у порядку `expected` Додатка А (`UA-26-0009` 1953.13 … `UA-26-0006` 720.00); `R2` → `[{"ring":"UA-26-0020","speed_m_per_min":1000.00}]` |
| `GET /races/R%201/results` | 404 `race_not_found` (такого `race_id` не надсилали) |
| `docker compose stop db`, `GET /races/R1/results` | `{"status":"unavailable"} 503` |
| `docker compose start db`, `GET /races/R3/results` | 200 `[{"ring":"UA-26-0030","speed_m_per_min":720.00}]`, `app` не перезапускався |
| `docker compose down -v` | код 0 |

Хеш коміту: `5d41867` (`Step 8: GET /races/{race_id}/results`). Хеш записано окремим комітом одразу після нього.

### Крок 9. Наскрізний тест на сценарії аналітика — виконано

Нового коду застосунку крок не додає (план, пункт 1): лише тест `tests/http/test_scenario.py`. Тому червоного запуску «до коду» немає; за планом (пункт 2) Т9.1 зелений одразу, а здатність падати доводить контрольний прогін зі зміненою фікстурою.

**Контрольний червоний прогін** (`tests/fixtures/fa.jsonl`: у події T2 seq 12 `true_time` `07:50:00Z` → `07:51:00Z`; фікстуру після прогону відновлено, `git diff` порожній):

```
E   AssertionError: order of the file
E     expected R1: … ('UA-26-0003', 1333.33) … ('UA-26-0004', 1000.00) …
E     actual   R1: … ('UA-26-0003', 1318.68) … ('UA-26-0008', 1000.00), ('UA-26-0004', 991.74) …
1 failed, 23 deselected
```

Падає саме на `UA-26-0003` і `UA-26-0004`, як вимагає план.

**Зелений запуск** (`./scripts/test.sh`, код виходу 0):

```
All checks passed!
Success: no issues found in 29 source files
tests/http/test_scenario.py .........................                    [ 66%]
============================= 338 passed in 40.40s =============================
```

Тести: Т9.1; Т9.2 — 20 запусків (зерна 1 … 20, кожен з порожньою базою, бо `pg_storage` чистить таблиці перед тестом; зерно в повідомленні про падіння); Т9.3 (вісім потоків, 72 події, порядок відповідей не перевіряється, лише кількість за статусами); Т9.4; Т9.5; Т9.6. Порівняння: кільця точно і в тому самому порядку, швидкості як `Decimal`. Т9.2 і Т9.3 вимагають рівно 36 `accepted`, решту `duplicate`, жодного `conflict`.

Т9.6 і «перезапуск процесу»: тест не зупиняє окремий процес, а закриває пул першого сервера (зʼєднання з базою зникають), піднімає другий сервер з новим пулом на тій самій `test-db` і перечитує три масиви. Пам'ять застосунку при цьому справді нова (нове сховище, новий пул), а справжній перезапуск контейнера `app` перевіряє крок 10 (`check-persistence.sh`).

Перевірка кроку з плану (пункт 7): `./scripts/test.sh` → код 0, Т9.1 … Т9.6 зелені.

Хеш коміту: `6222eb9` (`Step 9: end-to-end test of the analyst's scenario`). Хеш записано окремим комітом одразу після нього.

### Крок 10. Дані переживають `down` і `up` — виконано

Команда: `./scripts/check-persistence.sh`. Тести груп і скрипт написано до тому. Групи `persist_write` і `persist_read` лежать у `tests/persistence/test_persistence.py` і за замовчуванням вимкнені (`addopts`), тож `./scripts/test.sh` їх не запускає. `persist_read` лише читає (`GET /races/CHK-R1/results`) і чекає `200 [{"ring":"CHK-UA-1","speed_m_per_min":1250.00}]`. `persist_write` надсилає `race` і `arrival` (обидві відповіді 200, `accepted` або `duplicate`), читає те саме.

**Червоний запуск** (Т10.1 до тому; `db` без тому, `down` прибрав контейнер разом з анонімним томом образу):

```
E   AssertionError: expected 200 [{"ring":"CHK-UA-1","speed_m_per_min":1250.00}], got 404 {"error":"race_not_found"}
FAILED tests/persistence/test_persistence.py::test_the_result_is_still_there
check-persistence: step 'persist-read' failed with exit code 1      (код виходу скрипта 1)
```

`persist-write` у цьому запуску зелений, червоний саме `persist-read`: так, як описує план.

**Т10.2 (негативний, один раз):** той самий скрипт на `compose.yaml` без рядка тому (тимчасова копія без `pgdata`, після запуску видалена) → код 1, у виводі `got 404 {"error":"race_not_found"}`. Це доводить, що скрипт перевіряє саме збереження.

**Зелений запуск** (Т10.1, `compose.yaml` з томом `pgdata`):

```
persist-write:  1 passed, 1 deselected
persist-read:   1 passed, 1 deselected
check-persistence: OK      (код 0)
```

**Т10.3 (повторний запуск):** скрипт двічі поспіль → обидва рази код 0. Що в другому прогоні `persist-write` отримав саме `duplicate`, тест не друкує: тест приймає `accepted` або `duplicate`. Побічне підтвердження: після другого прогону прямий `POST /events` тих самих двох подій дав `{"status":"duplicate"}` на обидві, а `GET /races/CHK-R1/results` — очікувану відповідь.

Перевірка кроку (пункт 7 плану): `docker volume ls` показує `pigeon-club_pgdata`; `./scripts/test.sh` → код 0, ruff `All checks passed!`, mypy `Success: no issues found in 30 source files`, pytest `338 passed, 2 deselected` (338 колишніх; 2 нові тести груп вимкнені за замовчуванням).

Хеш коміту: `3e7503f` (`Step 10: data survive down and up, check-persistence.sh`).

### Крок 11. Симулятор таймерів — виконано

Команда: `docker compose --profile test run --rm --build tests pytest tests/simulator`, потім `./scripts/test.sh` і `./scripts/check-simulator.sh`. Тести написано до коду; до них додано каркас: заглушки `simulator/generator.py` (повертає порожні списки), `sender.py` (`send_event` повертає «відхилено», `self_check` повертає `False`), `__main__.py` (код 1), `Dockerfile` із `COPY simulator/`, `simulator/season.json`.

**Червоний запуск** (заглушки; перший тест падає на довжині, як описує план, п. 2):

```
>       assert len(t2) == 12
E       assert 0 == 12
FAILED tests/simulator/test_generator.py::test_t11_1_the_first_events_of_sim_t2
44 failed, 2 passed in 11.59s
```

Два зелені в червоному запуску: `test_generate_does_not_change_its_input` (заглушка нічого не змінює) і Т11.14 (перевіряє файл сезону, а не код).

**Зелений запуск** (генератор, надсилання, самоперевірка, режими):

```
tests/simulator: 46 passed in 16.13s
./scripts/test.sh: ruff All checks passed!; mypy Success: no issues found in 37 source files; 384 passed, 2 deselected in 52.75s
```

Тести: Т11.1 … Т11.5, Т11.8, Т11.14 — у `test_generator.py` (з очікуваними годинниками з плану літералами); Т11.9, Т11.10 і самоперевірка (Т11.11 на підставному застосунку), режими, налаштування — у `test_sender.py`; Т11.6, Т11.7, Т11.11, Т11.12, Т11.13 (зерна 1, 2, 3) — у `test_season_through_app.py` на справжньому HTTP і `test-db`. Т11.7 має літерали «лише основна група» з плану. Окремий тест перевіряє три винятки `SIM-R2` (`-0005` і `-0006` немає, `-0007` — 720.00).

**Мутації** (код повертався після кожної): порядок «пізня група не остання» (реверс плану) → червоний `test_t11_8_the_plan_of_a_cycle`; повтор відповіді 4xx → червоні `test_a_400_is_not_repeated` і Т11.10 (з `--timeout=3`, інакше нескінченний цикл); `clock_check`, що зсуває годинник, → помилка сезону в генераторі, тести червоні.

**На піднятому compose** (з обхідними шляхами середовища):

- `./scripts/check-simulator.sh` → код 0; вивід: `SIM CYCLE n=1 events=45 accepted=41 duplicate=4 conflict=0 rejected=0`, `SIM CHECK PASS races=4`. Другий запуск на тій самій базі: `accepted=0 duplicate=45`, `SIM CHECK PASS races=4`, код 0.
- `docker compose up -d --wait` → код 0; через 60 с `docker compose logs simulator` має три цикли, кожен з `SIM CHECK PASS races=4`, `accepted=0`; `docker compose ps` показує `db`, `app` (healthy) і `simulator` (running).
- `docker compose stop simulator` → зупинився за секунди (обробник SIGTERM), `app` і `db` працюють, `curl /races/SIM-R1/results` віддає шість рядків (`SIM-UA-26-0001` 1953.13 … `SIM-UA-26-0007` 1000.00).
- `docker compose stop app` при працюючому симуляторі → у журналі `SIM RETRY`; після `start app` симулятор працює далі (після перезапуску симулятора — `SIM RETRY attempt=1 reason=URLError waiting for http://app:8080/healthz` і далі `SIM CHECK PASS`). Тіло відмови посеред циклу окремо перевірено тестом Т11.9 на підставному сервері.
- `./scripts/check-persistence.sh` після змін compose → `check-persistence: OK`.

Хеш коміту: e91cd5b (`Step 11: timer simulator`)

### Крок 12. Дві архітектури і лише безкоштовні локальні образи — виконано

Команда: `sh scripts/check-platforms.sh --self-test`, далі `./scripts/check-platforms.sh`. Рівня pytest у цього кроку немає: Т12.1, Т12.6, Т12.7 — самоперевірка самого скрипта (так сказано в плані), Т12.2 … Т12.5 — запуски скрипта. Самоперевірку написано до функцій.

**Червоний запуск** (скрипт має лише самоперевірку; три функції рішень — заглушки: `missing_platforms` повертає порожньо, `classify_error` завжди `fail`, `summary_code` завжди 0):

```
  FAIL T12.1 only amd64: got '', want 'linux/arm64'
  FAIL T12.1 amd64 and arm/v7: got '', want 'linux/arm64'
  FAIL T12.6 429 from mirror: got 'fail', want 'rate'
  FAIL T12.6 toomanyrequests: got 'fail', want 'rate'
  FAIL T12.6 failed to do request: got 'fail', want 'unavailable'
  FAIL T12.7 fail and unverified: got '0', want '1'
  FAIL T12.7 only unverified: got '0', want '2'          (код виходу 1)
```

Сім із дванадцяти початкових випадків червоні. П'ять зелених збігаються із заглушками випадково (відповідь заглушки така сама, як очікувана: `fail` для «not found», «access denied» і невідомого тексту, порожній результат для amd64 + arm64/v8, код 0 для «усе знайдено»); вони стають доказом лише разом із мутаціями нижче.

**Зелений запуск** (`sh scripts/check-platforms.sh --self-test`, код 0): 17 випадків `ok`, жодного `FAIL`. До дванадцяти додано шість: лише arm64 без amd64, рядок `Platforms:` команди `buildx inspect` із `*` і варіантами, builder без arm64 (рядок із середовища), два випадки порядку правил Т12.6 (див. мутацію 3).

**Мутації самоперевірки** (копії скрипта поза репозиторієм):

| Зміна | Результат |
|---|---|
| збіг платформи за префіксом `linux/arm` | `FAIL T12.1 amd64 and arm/v7: got '', want 'linux/arm64'` |
| збіг платформи за точним рівнянням | `FAIL T12.1 amd64 and arm64/v8` і `FAIL T12.1 only arm64/v8` |
| правило 429 переставлено після правила недоступності | `FAIL T12.6 429 wins over failed to do request: got 'unavailable', want 'rate'` (без двох доданих випадків ця мутація була б зеленою: шість текстів плану правил не перетинають) |

**Запуски скрипта в цьому середовищі** (змінна `COMPOSE_FILE` не потрібна скриптові; базові образи з Docker Hub дають 429):

| Що | Команда / умова | Фактично |
|---|---|---|
| Т12.2 / Т12.3 на репозиторії, як є | `./scripts/check-platforms.sh` | чотири рядки `НЕ ПЕРЕВІРЕНО: реєстр обмежив запити (429) для …` (по одному на `imagetools inspect` і `pull` для кожного з двох образів), `ПРОВАЛ: збирання ./Dockerfile для linux/amd64: … pip install … exit code: 1` (усередині збирання немає проксі, `docs/05-environment.md`), `НЕ ПЕРЕВІРЕНО: немає емуляції для linux/arm64`, `OK: зовнішніх адрес у коді немає`; підсумок `провалів 1, не перевірено 5`, код 1 |
| те саме з обхідним шляхом збирання | `CHECK_PLATFORMS_BUILD_ARGS="--network host --build-arg HTTPS_PROXY=… --build-context python:3.14.11-slim-trixie=docker-image://local/python-proxy:3.14.11-slim-trixie"` | `OK: збирання ./Dockerfile для linux/amd64`; решта як вище; `провалів 0, не перевірено 5`, код 2 |
| Т12.2 (успішний шлях) із підставним `docker` поза репозиторієм | `docker` у `PATH` спрямовує `imagetools inspect` і `pull` для імен Docker Hub на `mirror.gcr.io/library/…`; решта команд справжні; обхідний шлях збирання | `OK: postgres:18.7-trixie: linux/amd64 linux/arm64/v8`, `OK: postgres:18.7-trixie: завантажується без облікового запису`, те саме для `python:3.14.11-slim-trixie`, `OK: збирання ./Dockerfile для linux/amd64`, `НЕ ПЕРЕВІРЕНО: немає емуляції для linux/arm64`, `OK: зовнішніх адрес у коді немає`; `провалів 0, не перевірено 1`, код 2 (Т12.3: рядок `Platforms:` має лише `linux/amd64…`) |
| образ без arm64 (підставний `docker` повертає `linux/amd64` і `linux/arm/v7`) | | `ПРОВАЛ: postgres:18.7-trixie: немає платформи linux/arm64` і те саме для `python`, код 1 |
| образ поза списком (тимчасовий `Dockerfile.tmp` з `FROM alpine:3 AS base`, `FROM base AS two`, `FROM scratch`; файл прибрано) | | `ПРОВАЛ: alpine:3: поза списком дозволених образів (python:3.14.11-slim-trixie postgres:18.7-trixie)`; імена етапів `base`, `two` і `scratch` образами не вважаються |
| Т12.4 (один раз) | у `pigeon/static/index.html` (файла сторінки ще немає, крок 13) тимчасово два рядки: `https://example.com/x.js` і `http://localhost:8080/x`; файл і папку прибрано | `ПРОВАЛ: зовнішня адреса в коді: pigeon/static/index.html:1:https://example.com/x.js`, код 1; адреса з `localhost` проходить |
| Т12.5, `docker compose config` | `env -i PATH=… HOME=… docker compose --env-file /dev/null --profile test config -q` (файла `.env` у репозиторії немає) | код 0 (той самий виклик скрипт виконує сам і бере з нього перелік образів) |
| Т12.5, завантаження без входу | `docker --config <порожня тимчасова папка> pull -q <образ>` | з Docker Hub: 429, `НЕ ПЕРЕВІРЕНО`; з `mirror.gcr.io` (підставний `docker`): код 0 |

Перевірка кроку з плану (пункт 7), з обхідними шляхами середовища (`COMPOSE_FILE` з додатковим файлом поза репозиторієм): `docker compose down` → код 0; `docker compose up -d --wait --build` → код 0, `docker compose ps`: `db` і `app` `(healthy)`, `simulator` `Up`; `curl -fsS http://localhost:8080/healthz` → `{"status":"ok"}`; `docker compose down && docker compose up -d --wait` → коди 0 і 0, ті самі три сервіси. `./scripts/test.sh` → код 0, `384 passed, 2 deselected`.

Хеш коміту: 02dcf2e (`Step 12: check-platforms.sh, platforms and free local images`)

### Крок 13. Суперечка «який птах найнадійніший, а який щоразу губиться» — виконано

Команди червоного запуску: `docker compose --profile test run --rm --build --no-deps tests pytest tests/core/test_season.py` (ядру база не потрібна) і `... tests pytest tests/http/test_api.py tests/http/test_event_loop_guard.py`. Тести написано до коду. Запускав з `COMPOSE_FILE`, що підключає додатковий файл середовища поза репозиторієм.

**Червоний запуск ядра** (`season_reliability` — заглушка, що повертає `[]`): `5 failed, 1 passed in 0.07s`, наприклад:

```
E   AssertionError: assert [] == [('SIM-UA-26-0001'...   (Т13.1, Т13.2, Т13.3: порожній список замість птахів)
```

Один зелений — «кільце, якого немає в `entries`, птаха не створює»: заглушка постійно порожня, тож твердження «немає зайвих птахів» виконується випадково. Після реалізації він перевіряє справжню властивість (кільце без запису не створює рядка).

**Червоний запуск HTTP** (маршрутів ще немає): `17 failed, 5 passed in 7.84s`. Приклади: `assert '{"error":"not_found"}' == '{"error":"race_not_found"}'` (Т13.10, `GET /api/v1/races/R1`), `assert 404 == 200` (`/api/v1/birds`, `/api/v1/races`, `GET /`). Це червоний стан Т13.10 за планом: тіло `not_found` і жодного запису шпигуна. П'ять зелених — п'ять запитів, що були в тесті-сторожі до кроку.

**Зелений запуск** (`./scripts/test.sh`, код виходу 0):

```
All checks passed!
Success: no issues found in 40 source files
================= 407 passed, 2 deselected in 60.52s (0:01:00) =================
```

Т13.1, Т13.2 і Т13.3 зелені з першої реалізації: числа таблиць плану збіглися з розрахунком без підгонки. Тести кроку: 6 у `tests/core/test_season.py`, 14 у `tests/http/test_api.py`, 3 нових запити в `test_event_loop_guard.py` (23 нових; 384 + 23 = 407).

Що перевіряють тести понад план: Т13.4 також перевіряє `doubtful` і `release_at` у `races` птаха; `flight_seconds` і час із дробовою частиною (3600.25; `.25Z`); аномалії в `/api/v1/races/{id}`; кількість записів у списку після відкидання повтору кільця; `race_id` зі скісною рискою; 503 від `DownStorage` і 500 від `BrokenStorage` на всіх трьох адресах; `POST /` дає 405, `/index.html` — 404; рівні дроби (1/3 і 2/6) упорядковуються за кількістю стартів, потім за кільцем; тексти сторінки з плану (на сторінці вони є дослівно).

**Сторінку** тест Т13.9 перевіряє лише за структурою. Вміст перевірено справжнім браузером (Chrome через Playwright, скрипт поза репозиторієм) на піднятому compose, після `down -v` і `./scripts/check-simulator.sh`:

```
SIM CYCLE n=1 events=45 accepted=41 duplicate=4 conflict=0 rejected=0
SIM CHECK PASS races=4
curl /api/v1/birds: 8 птахів, перший ['SIM-UA-26-0001'], останній ['SIM-UA-26-0002'] always_lost=True
браузер: рядків у таблиці птахів 8
  SIM-UA-26-0006  долетів 3 з 4  захід не зафіксовано: 0  не можемо підтвердити: 1
  SIM-UA-26-0002  долетів 0 з 4  захід не зафіксовано: 4  не можемо підтвердити: 0  щоразу губиться
  станом на 2026-12-11T15:50:02Z; запізнілі події можуть змінити таблицю
  після вибору SIM-R2: SIM-UA-26-0007  долетів  SIM-UA-26-0007  2026-05-10T08:05:00Z  720.00 швидкість — нижня межа
помилок у консолі: []
```

Перший показ дав `720` замість `720.00`: `JSON.parse` перетворює токен у число. Виправлено: перед розбором сторінка перетворює токен швидкості на текстове значення (`"speed_m_per_min":720.00` стає `"speed_m_per_min":"720.00"`). Окремо: запит `favicon.ico` давав 404 у консолі, тепер у сторінці порожня іконка `data:,`. Дані попереднього запуску в томі `pgdata` (рядки `CHK-`) давали дев'ять птахів замість восьми: перевірку виконано після `docker compose down -v`.

Перевірка кроку з плану (пункт 7): `./scripts/test.sh` → код 0 (вивід вище); `curl -s http://localhost:8080/api/v1/birds` → вісім птахів із префіксом `SIM-`, перший `SIM-UA-26-0001`, останній `SIM-UA-26-0002` із `"always_lost":true`; сторінка — див. вище. `./scripts/check-platforms.sh --self-test` → код 0, а пошук зовнішніх адрес у повному запуску дає `OK: зовнішніх адрес у коді немає` (сторінку охоплено, `http://` і `https://` у ній немає).

Хеш коміту: 4628b75 (`Step 13: season reliability, /api/v1 addresses and the page`)

### Крок 14. Документи для рецензента і перевірка чистим клоном — виконано

Команди: `./scripts/check-clean-clone.sh` (Т14.1, Т14.2), пошук рядків `A-1` … `A-25` (Т14.4). Запуски з `COMPOSE_FILE`, що підключає додатковий файл середовища поза репозиторієм (збирання з `network: host`, проксі, підміна базового образу; `docs/05-environment.md`); сам скрипт нічого про середовище не знає, змінна лише передається далі в клон.

**Червоний запуск Т14.1.** Скрипта ще немає:

```
/bin/bash: line 1: ./scripts/check-clean-clone.sh: No such file or directory
код 127
```

Після написання скрипта, до коміту (файл у git ще не доданий, дерево нечисте):

```
check-clean-clone: незакомічені зміни; закоміть їх: клон бачить лише те, що є в git
?? scripts/check-clean-clone.sh
код 1
```

Це і є Т14.1: скрипт відмовляється до будь-яких дій (клона і `docker compose` не було).

**Зелений запуск Т14.2** (після коміту `1eac9f7`; повторено на `58afd86`, виводи однакові; тривалість 1 хв 47 с):

```
check-clean-clone: ==> git clone
check-clean-clone: ==> docker compose up -d --wait        (db, app, simulator Healthy)
check-clean-clone: ==> ./scripts/test.sh
All checks passed!
Success: no issues found in 40 source files
================= 407 passed, 2 deselected in 62.02s (0:01:02) =================
check-clean-clone: ==> ./scripts/check-simulator.sh
SIM CYCLE n=1 events=45 accepted=0 duplicate=45 conflict=0 rejected=0
SIM CHECK PASS races=4
check-clean-clone: OK
код 0
```

`accepted=0 duplicate=45`: сервіс `simulator`, піднятий командою `up`, уже відіграв перший цикл на цій базі. Після виходу: жодного контейнера проєкту `pigeon-clean-clone`, його тому немає, тимчасової папки немає.

**Т14.3 (порт 18080 зайнятий) не виконано.** Я хотів на час запуску зайняти порт 18080 тимчасовим слухачем (`python3 -m http.server 18080`) і переконатися, що `up` дає ненульовий код, а скрипт прибирає за собою. Автоматична перевірка дозволів заблокувала цю команду («Undermining Oversight»); іншим способом її не повторював. Поведінку гарантує лише код: `step` зупиняє скрипт із кодом команди, `trap … EXIT` викликає `cleanup`. Це не доведено запуском; людина може повторити перевірку сама.

**Т14.4 (документи).** Кожну команду README виконано в окремому клоні (`git clone` у папку поза репозиторієм, проєкт `pigeon-readme`, порт 8080 за замовчуванням):

| Команда з README | Фактично |
|---|---|
| `docker compose up -d --wait`, `curl -fsS http://localhost:8080/healthz` | код 0; `{"status":"ok"}` |
| `curl -s -X POST … ring_replaced A-1 A-2`, двічі | `{"status":"accepted"}`, потім `{"status":"duplicate"}` |
| `curl -s http://localhost:8080/races/R1/results` до подій | `{"error":"race_not_found"}` 404 |
| цикл `while … < tests/fixtures/fa.jsonl` | 36 відповідей `{"status":"accepted"}` |
| `curl -s http://localhost:8080/races/R1/results` після | 9 записів; перший `UA-26-0009` 1953.13, другий `UA-26-0001` 1379.31 |
| `/api/v1/birds`, `/api/v1/races`, `/api/v1/races/SIM-R2`, `/api/v1/conflicts`, `GET /` | JSON, JSON, JSON, `{"conflicts":[]}`, 200 |
| `docker compose logs simulator`, `docker compose stop simulator` | `SIM CHECK PASS races=4`; зупинено лише `simulator` |
| `docker compose down`; `APP_PORT=9090 docker compose up -d --wait` | код 0; `/healthz` на 9090 `{"status":"ok"}`, результати `R1` на місці |
| `docker compose down -v` | код 0, том видалено |
| `./scripts/check-persistence.sh` | код 0, `check-persistence: OK` |
| `./scripts/check-platforms.sh --self-test` | код 0, усі випадки `ok` |
| `./scripts/check-platforms.sh` | без прапорців середовища код 1 (збирання всередині без проксі), з `CHECK_PLATFORMS_BUILD_ARGS` код 2: `провалів 0, не перевірено 5` |
| `./scripts/check-simulator.sh`, `./scripts/test.sh` | у складі `check-clean-clone.sh`, див. вище |

Приклад у README спершу показував один запис `[{"ring":"UA-26-0001",…}]` для `R1` без подій: це було неправдою; виправлено на 404 до подій і дев'ять записів після сценарію (коміт `58afd86`).

Рядки `A-1` … `A-25` у `docs/ASSUMPTIONS.md`: `grep -c '^| A-[0-9]* |'` → 25, і кожен із 25 ідентифікаторів зустрічається рівно один раз. Рядок `A-23` каже про активний час кандидата і посилається на `docs/01-grilling.md`, питання 1.

**Перевірка кроку з плану (пункт 7).** `./scripts/check-clean-clone.sh` → код 0. `docs/MISSING.md` не містить кроків плану. README відкривається розділом «Що це» (три речення), а розділ «Запуск» із командою і адресою йде одразу за ним.

**Чисел для README немає.** План вимагає в розділі про роботу з агентами два числа (активний час кандидата, час роботи агентів). Їх вносить оркестратор з `docs/worklog.md`; виконавець їх не рахував і фактів про кандидата не стверджував. У README лишено заголовок «Як працювали з AI-агентами» і речення «Див. `docs/worklog.md`.». Розділ «Технології і чому» каже, що стек запропонував агент і його погоджено в суперечці, і нічого не стверджує про щоденний стек кандидата.

Хеші комітів: `1eac9f7` (`Step 14: reviewer documents and clean clone check`), `58afd86` (`Step 14: README example with the analyst scenario`). Звіт із підсумковою перевіркою: `7b409ec` (`Step 14: code report, final check, STATUS: DONE`). Цей рядок із хешем записано ще одним комітом.

## Доопрацювання за ревʼю коду

Запуск 11. Підстава: `docs/06-code-review.md` (`VERDICT: FAIL`), завдання В4-1 … В4-11 з розділу «Спроба 4» у `docs/02-plan.md`. Усі запуски з обхідними шляхами середовища (`COMPOSE_FILE` з додатковим файлом поза репозиторієм, `docs/05-environment.md`). Повна перевірка після кожного завдання: `./scripts/test.sh`. Для червоного запуску без бази: `docker compose --profile test run --rm --build --no-deps tests pytest <файли> -k <вибір>`. Хеш коміту завдання записано окремим комітом наприкінці розділу (коміт не може містити власного хеша).

### В4-1. `meters_value`: запис довший за 100 символів — «немає значення» (Т4.22)

Тести: `tests/core/test_numbers.py` (змінено перше твердження `test_many_digits_do_not_make_it_slow_or_fail`, як вимагає план; додано Т4.22 (а) і (в)), `tests/core/test_race.py` (Т4.22 (б)). Сталу `MAX_METERS_TOKEN = 100` додано до червоного запуску (без неї тест не імпортувався б), перевірки довжини ще не було.

Червоний запуск (`pytest tests/core/test_numbers.py tests/core/test_race.py -k "t4_22 or many_digits"`):

```
E   Failed: Timeout (>5.0s) from pytest-timeout.
FAILED tests/core/test_numbers.py::test_many_digits_do_not_make_it_slow_or_fail
FAILED tests/core/test_numbers.py::test_t4_22_a_million_digits_is_no_value_at_once
FAILED tests/core/test_numbers.py::test_t4_22_the_length_limit_is_100_characters
FAILED tests/core/test_race.py::test_t4_22_b_a_million_digit_distance_is_no_distance_at_once
4 failed, 89 deselected in 27.98s
```

Причини: (а) і (б) не вкладаються в 5 с (обмеження тесту; одне перетворення триває ~14 с), у (в) запис на 101 символ дає значення, а не `None`.

Код: перший рядок `meters_value` — `if len(token) > MAX_METERS_TOKEN: return None`.

Зелений запуск `./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `410 passed, 2 deselected in 60.13s` (407 + 3).

Коміт: `af35a87` (`Fix V4-1: …`).


### В4-2. Приймання: запис метрів довший за 100 символів — `invalid_field:distances_m` (Т6.10, Т7.21)

Тести: `tests/ingest/test_normalize.py` (Т6.10), `tests/http/test_events.py` (Т7.21: подія з дефекту ревʼю, 12 записів і число на мільйон цифр, тіло близько 1 000 400 байт).

Червоний запуск (Т6.10: `pytest tests/ingest -k t6_10`; Т7.21: `docker compose --profile test run --rm --build tests pytest tests/http/test_events.py -k t7_21`):

```
tests/ingest/test_normalize.py:350: AssertionError   (101 символ: Normalized(...) замість Invalid('invalid_field:distances_m'))
tests/http/test_events.py:299: AssertionError        (assert 200 == 400)
```

Код: у `_race` після перевірки `NumberToken` — `if len(meters) > MAX_METERS_TOKEN: raise _Bad("distances_m")`.

Зелений запуск `./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `412 passed, 2 deselected in 61.91s` (410 + 2).

Коміт: `123753d` (`Fix V4-2: …`).


### В4-3. `compute_race`: одна відстань — одне перетворення (Т4.25)

Тест: `tests/core/test_race.py::test_t4_25_…` (три записи в одній голубʼятні, `meters_value` у модулі `pigeon.core.race` підмінено лічильником).

Червоний запуск (`pytest tests/core/test_race.py -k t4_25`, без бази):

```
E       AssertionError: assert ['100000', '100000', '100000'] == ['100000']
E         Left contains 2 more items, first extra item: '100000'
FAILED tests/core/test_race.py::test_t4_25_one_distance_is_converted_once_per_race
```

Код: у `compute_race` словник `distances` за `loft_id` (значення — `Fraction | None`); `meters_value` викликається лише для першої появи голубʼятні.

Зелений запуск `./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `413 passed, 2 deselected in 61.58s` (412 + 1).

Коміт: `cb4ab7f` (`Fix V4-3: …`).


### В4-4. `RingIndex`: граф замін будується один раз на виклик (Т4.23, Т13.12)

Тести: `tests/core/test_race.py` (Т4.23: 20 000 записів, 2000 замін), `tests/core/test_season.py` (Т13.12: 100 перегонів по 100 записів), `tests/core/test_rings.py` (додатковий: клас запамʼятовується для кожного свого кільця). Т3.1 … Т3.8 і Т4.19 не змінювалися.

Червоний запуск (`pytest tests/core/test_race.py tests/core/test_season.py -k "t4_23 or t13_12"`, без бази):

```
E   assert (13500.988195391 - 13467.329152251) < 3          (Т4.23: 33,7 с замість 3 с)
E   Failed: Timeout (>5.0s) from pytest-timeout.            (Т13.12)
2 failed, 33 deselected in 38.82s
```

Код: `pigeon/core/rings.py` — клас `RingIndex(replacements)` з `class_of(ring)`; функції `class_of(replacements, ring)` і `same_bird` лишилися з тією самою поведінкою і працюють через нього. `compute_race` створює один `RingIndex` на виклик, `season_reliability` — один на виклик для словника класів.

Зелений запуск: `pytest -k "t4_23 or t13_12" --durations=3` → `2 passed`, Т13.12 0,34 с, Т4.23 0,11 с. `./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `416 passed, 2 deselected in 60.77s` (413 + 3).

Коміт: `7ba04e5` (`Fix V4-4: …`).


### В4-5. `compute_race`: заходи шукаються за кільцем (Т4.24)

Тест: `tests/core/test_race.py::test_t4_24_…` (30 000 записів, 5000 заходів таймера `T`, `clock_check` із нульовим зсувом; рівно 5000 `finished`, кожне кільце отримало свій захід). Т4.8, Т4.9, Т4.19 лишилися без змін.

Червоний запуск (`pytest tests/core/test_race.py -k t4_24`, без бази):

```
E   assert (13650.453754196 - 13639.271084374) < 3          (11,2 с замість 3 с)
FAILED tests/core/test_race.py::test_t4_24_arrivals_are_found_by_ring
```

Код: один раз на виклик словник «кільце → заходи цих перегонів» (з номером заходу в списку); кандидати запису — заходи з його кільцем плюс заходи з кожним іншим кільцем його класу, яке не є кільцем жодного запису цих перегонів; кандидати впорядковуються за номером у списку заходів, тож порядок і результат ті самі, що були (правило 4 не змінювалося).

Зелений запуск: `pytest -k t4_24 --durations=2` → `1 passed`, 0,25 с. `./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `417 passed, 2 deselected in 59.45s` (416 + 1).

Коміт: `69a6bf7` (`Fix V4-5: …`).


### В4-6. `POST /events`: тіло не довше за 1 048 576 байт (Т7.22)

Тести: `tests/http/test_events.py` — у порядку плану: 1 048 577 байт → 413 `{"status":"invalid","reason":"body_too_large"}`; те саме частинами без `Content-Length` → 413; два рядки журналу `event_invalid status=413 reason=body_too_large` (WARNING); усі таблиці порожні; рівно 1 048 576 байт → 200 `accepted`; та сама подія на 62 байти → 200 `duplicate`; тіло на межі частинами → `duplicate`. Другий тест — шпигун (`SpyStorage`): жодного виклику сховища для 413.

Червоний запуск (`docker compose --profile test run --rm --build tests pytest tests/http/test_events.py -k t7_22`):

```
E   assert (200, '{"status":"accepted"}') == (413, '{"stat..._too_large"}')
E   assert 200 == 413
2 failed, 27 deselected in 0.77s
```

Код: `pigeon/web.py` — стала `MAX_BODY`, `_read_body`: `Content-Length` з одних ASCII-цифр і більший за межу → `None` без читання (довжина заголовка порівнюється за кількістю цифр, `int()` лише для не довшого за 7 цифр), інакше читання частинами через `request.stream()` із припиненням після перевищення; `post_events` на `None` пише рядок журналу й віддає 413. Тіло до межі передається в `service.ingest_event` як раніше.

Зелений запуск `./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `419 passed, 2 deselected in 61.59s` (417 + 2).

Коміт: `37579d8` (`Fix V4-6: …`).


### В4-7. `race_id` зі шляху, який не є ідентифікатором, — 404 без звернення до сховища (Т8.14)

Тести: `tests/http/test_results.py::test_t8_14_…` (запити `/races/%00/results`, `/api/v1/races/%00`, `/races/<256 літер a>/results` до справжньої бази: 404 `{"error":"race_not_found"}`, у журналі рівня ERROR нічого; ті самі три запити до `SpyStorage`: жодного виклику); `tests/ingest/test_normalize.py` (додатковий: `is_identifier`). Публічну `is_identifier` додано в `pigeon/ingest.py` до червоного запуску (інакше тести не імпортувалися), у `service` вона ще не використовувалася.

Червоний запуск (`docker compose --profile test run --rm --build tests pytest tests/http/test_results.py tests/ingest -k "t8_14 or is_identifier"`):

```
psycopg.DataError: PostgreSQL text fields cannot contain NUL (0x00) bytes
FAILED tests/http/test_results.py::test_t8_14_a_race_id_that_cannot_exist_is_404_and_storage_is_not_called
1 failed, 1 passed, 129 deselected in 0.50s
```

Код: `is_identifier(text)` — та сама перевірка, що була в `_identifier` для рядка (`_identifier` тепер викликає її); `race_results` і `race_detail` першим рядком віддають 404 `race_not_found`, якщо `race_id` не є ідентифікатором.

Зелений запуск `./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `421 passed, 2 deselected in 60.72s` (419 + 2).

Коміт: `0ba074c` (`Fix V4-7: …`).


### В4-8. `/api/v1/races`: порядок за моментом `release_at` (Т13.11)

Тест: `tests/http/test_api.py::test_t13_11_…` (перегони `SORT-A-later` з `…06:00:00.5Z` і `SORT-B-earlier` з `…06:00:00Z`; додано третіх, `SORT-0-same`, з тим самим моментом, що в B, записаного як `+00:00`, — за рівних моментів порядок за `race_id`).

Червоний запуск (`docker compose --profile test run --rm --build tests pytest tests/http/test_api.py -k t13_11`):

```
E   AssertionError: assert ['SORT-A-late...RT-B-earlier'] == ['SORT-0-same...SORT-A-later']
E   At index 0 diff: 'SORT-A-later' != 'SORT-0-same'
1 failed, 14 deselected in 0.54s
```

Код: `races_list` сортує за парою (`release_at` як ціле, `race_id`), а не за текстом часу.

Зелений запуск `./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `422 passed, 2 deselected in 62.89s` (421 + 1).

Коміт: `d87ffca` (`Fix V4-8: …`).


### В4-9. `format_moment` у `pigeon/core/moments.py` (Т6.9)

Тест: `tests/ingest/test_normalize.py::test_t6_9_format_moment` (шість значень із плану; для кожного `parse_moment(format_moment(x))` дає `x`). Т13.4 … Т13.8 лишилися без змін.

Червоний запуск (`pytest tests/ingest`, без бази):

```
E   ImportError: cannot import name 'format_moment' from 'pigeon.core.moments' (/srv/pigeon/core/moments.py)
1 error in 0.15s
```

Код: `_time` перенесено з `pigeon/service.py` у `pigeon/core/moments.py` під назвою `format_moment(us: int) -> str` без зміни поведінки; `service` імпортує її (усі виклики `_time` замінено).

Зелений запуск `./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `428 passed, 2 deselected in 60.28s` (422 + 6).

Коміт: `7f3fe59` (`Fix V4-9: …`).


### В4-10. Документи: `README.md`, `docs/ASSUMPTIONS.md`, `docs/MISSING.md` (Т14.6)

Тексти вписано з підрозділу «Тексти для документів» плану дослівно (розділ README і розділ MISSING програмно звірено з текстом плану: збіг). Т14.6 — перевірка командами (`grep -c`), без pytest.

Червоний запуск (до змін; кількість збігів):

```
README 'Хто має доступ': 0
README три твердження: 0 0 0
ASSUMPTIONS 'Межа тіла': 0
ASSUMPTIONS Р-8 '100 символів': 0
MISSING рядок про межу тіла: 1
MISSING 'Вартість читання': 0
```

Зміни: README — розділ «Хто має доступ» після «Як надіслати свій сценарій»; `docs/ASSUMPTIONS.md` — рядки `Р-8`, `A-19`, `A-22`, `Р-9` і новий рядок «Межа тіла» після `Р-11`; `docs/MISSING.md` — прибрано рядок про верхню межу тіла, додано три рядки в «Не робимо» і розділ «Вартість читання».

Зелений запуск (ті самі команди після змін):

```
README 'Хто має доступ': 1
README три твердження: 1 1 1
ASSUMPTIONS 'Межа тіла': 1
ASSUMPTIONS Р-8 '100 символів': 1
MISSING рядок про межу тіла: 0
MISSING 'Вартість читання': 1
```

`./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `428 passed, 2 deselected in 60.29s` (без змін).

Коміт: `48db704` (`Fix V4-10: …`).


### В4-11. `.gitignore` і файл `.pyc` в індексі (Т14.5)

Т14.5 — перевірка командами, без pytest. Червоний запуск до змін:

```
$ git ls-files '*.pyc'
scratch/__pycache__/verify_examples.cpython-313.pyc
```

Зміни: у `.gitignore` додано `__pycache__/` і `*.pyc`; `git rm --cached scratch/__pycache__/verify_examples.cpython-313.pyc` (файл на диску лишився, історія не переписувалася, `S-2`).

Зелений запуск (після коміту): `git ls-files '*.pyc'` — нічого; після `python3 scratch/verify_examples.py` `git status --porcelain` — нічого.

`./scripts/test.sh`: код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `428 passed, 2 deselected` (без змін).

Коміт: `c3b8734` (`Fix V4-11: …`).

### Відповідь на блокувальний дефект 1

Дефект: одна подія `race` до 1 МіБ із числом метрів на мільйон цифр зупиняла застосунок під час кожного читання, навіть після перезапуску (`docs/06-code-review.md`, дефект 1). Умови виправлення з ревʼю і де вони виконані:

| Умова ревʼю | Чим виконано | Тест |
|---|---|---|
| верхня межа часу не залежить від кількості цифр метрів | запис числа не довший за 100 символів: приймання відмовляє (В4-2), розрахунок для довшого запису в базі одразу дає «немає значення» (В4-1) | Т6.10, Т4.22 |
| не залежить від кількості записів, що посилаються на одну відстань | одна відстань — одне перетворення на перегони (В4-3) | Т4.25 |
| подія до 1 МБ не зупиняє `/healthz` | подія з дефекту відхиляється за 0,02 с з 400 і не потрапляє в базу; тіло понад 1 048 576 байт дає 413 без читання (В4-6) | Т7.21, Т7.22 |
| подія, що вже лежить у базі, не зупиняє після перезапуску | перевірка довжини першою дією `meters_value` (В4-1) | Т4.22 (б) |
| тест з обмеженням часу на число з близько мільйона цифр | `meters_value` (Т4.22 а), `compute_race` на 2500 записів (Т4.22 б), `normalize` (Т6.10), `POST /events` (Т7.21) | там само |
| рішення записане в плані й `docs/ASSUMPTIONS.md` | Р-8, Р-9, `docs/ASSUMPTIONS.md` (рядки Р-8, A-19, A-22, Р-9, «Межа тіла») | Т14.6 (В4-10) |

Перевірено ще й на працюючому застосунку (compose, `docker compose up`, обхідні шляхи середовища). Подія з дефекту (12 записів, число на мільйон цифр, тіло 1 000 467 байт): `POST /events` → 400 `invalid_field:distances_m` за 0,021 с, `/healthz` → 200 за 0,003 с, у таблиці `races` рядка немає. Тіло 1 048 577 байт → 413 за 0,005 с. Подія, яка вже лежить у базі (рядки вставлено SQL-ом: 12 записів і `1.` та мільйон сімок, тобто те, що приймання пропустило б до цієї правки; після перевірки рядки видалено): `GET /races/V4-OLD/results` → 200 за 0,010 с, `/api/v1/races` → 200 за 0,013 с, `/api/v1/birds` → 200 за 0,018 с (за ревʼю — 165 с і понад 9 годин). `GET /races/%00/results` і `GET /api/v1/races/%00` → 404.

Додаткові числа вимірів з плану (Т4.23, Т4.24, Т13.12) у цьому запуску: Т4.23 0,11 с (червоний стан 33,7 с), Т4.24 0,25 с (11,2 с), Т13.12 0,34 с (понад 5 с, тест перерваний обмеженням).

## Підсумкова перевірка

Виконано на коміті `58afd86` (код застосунку далі не змінювався; після нього лише цей звіт). Усі запуски з обхідними шляхами середовища (`docs/05-environment.md`).

| Що | Команда | Фактичний вивід |
|---|---|---|
| усі тести і статичні перевірки в чистому клоні | `./scripts/check-clean-clone.sh` (всередині `./scripts/test.sh`) | `All checks passed!` (ruff), `Success: no issues found in 40 source files` (mypy), `407 passed, 2 deselected in 62.02s`, код 0 |
| `docker compose up` | у складі `check-clean-clone.sh`: `up -d --wait` | `db`, `app`, `simulator` `Healthy`, код 0 |
| `down` і повторний `up` | у робочій папці: `up -d --wait`, `down`, `up -d --wait`, `down` | коди 0, 0, 0, 0; після другого `up`: `app` і `db` `(healthy)`, `simulator` `Up`; `GET /healthz` → `{"status":"ok"}` |
| дані переживають `down` і `up` | `./scripts/check-persistence.sh` (у клоні) | код 0, `check-persistence: OK` |
| симулятор | `./scripts/check-simulator.sh` (у складі `check-clean-clone.sh`) | `SIM CHECK PASS races=4`, код 0 |
| платформи | `./scripts/check-platforms.sh --self-test`; повний запуск | самоперевірка код 0; повний запуск код 2 (`провалів 0, не перевірено 5`) лише з прапорцями збирання середовища |
| відмова на нечистому дереві (Т14.1) | `./scripts/check-clean-clone.sh` до коміту | код 1, `незакомічені зміни` |
| порт 18080 зайнятий (Т14.3) | не виконано | див. крок 14: перевірку заблокувала система дозволів |

Кількість тестів: 407 (384 після кроку 12 + 23 кроку 13); крок 14 тестів `pytest` не додає. Підсумкова перевірка зелена, крім двох місць, які названо в розділі «Що не перевірено і чому»: Т14.3 і arm64.

Нижче перевірки попередніх кроків, лишені як були.

- `./scripts/test.sh` після кроку 13 → код 0, ruff `All checks passed!`, mypy `Success: no issues found in 40 source files`, pytest `407 passed, 2 deselected` (384 + 23 кроку 13: 6 у `test_season.py`, 14 у `test_api.py`, 3 запити в тесті-сторожі).
- `./scripts/check-simulator.sh` після `down -v` → код 0, `SIM CHECK PASS races=4` (`accepted=41 duplicate=4`); `/api/v1/birds` і сторінка в браузері — див. крок 13.

- `./scripts/check-platforms.sh --self-test` → код 0, 17 випадків `ok` (крок 12).
- `./scripts/check-platforms.sh` → у цьому середовищі код 2 (з обхідним шляхом збирання) або 1 (без нього, бо збирання всередині не має проксі): таблиця вище. `провалів 0` лише з обхідним шляхом збирання; код 0 на цій машині неможливий (немає емуляції arm64, Docker Hub відповідає 429).
- `./scripts/test.sh` після кроку 12 → код 0, ruff `All checks passed!`, mypy `Success: no issues found in 37 source files`, pytest `384 passed, 2 deselected` (крок 12 pytest-тестів не додає).
- `docker compose down`, `up -d --wait`, `down`, `up -d --wait` → коди 0; `docker compose ps`: `db`, `app` healthy, `simulator` Up (крок 12).

- `./scripts/check-simulator.sh` → код 0, `SIM CHECK PASS races=4` (двічі поспіль; у другому прогоні `accepted=0`) (крок 11).
- `./scripts/test.sh` після кроку 11 → код 0; ruff `All checks passed!`; mypy `Success: no issues found in 37 source files`; pytest `384 passed, 2 deselected` (338 + 46 кроку 11: 11 у `test_generator.py`, 27 у `test_sender.py`, 8 у `test_season_through_app.py`).

- `./scripts/check-persistence.sh` → код 0 двічі поспіль (крок 10): `down`, `up`, запис, `down`, `up`, читання. Повторний `up` після `down` перевірено цим скриптом.

- `./scripts/test.sh` → код 0; ruff `All checks passed!`; mypy `Success: no issues found in 29 source files`; pytest `338 passed, 2 deselected` (після кроку 10; 2 — групи `persist_*`, які запускає лише `check-persistence.sh`).
- `docker compose up -d --wait` → код 0; `down` → код 0 (вивід вище).

Кількість тестів: 338 = 313 після кроку 8 + 25 кроку 9 (Т9.1; Т9.2 × 20 зерен; Т9.3 … Т9.6 — по одному; усі в `tests/http/test_scenario.py`). 313 = 296 після кроку 7 + 17 кроку 8 (16 у `tests/http/test_results.py`, один новий запис у `REQUESTS` тесту-сторожа). 296 = 248 після кроку 6 + 48 кроку 7 (26 у `tests/http/test_events.py`, 2 у `test_event_loop_guard.py`, 5 у `tests/core/test_model.py`, 15 у `tests/core/test_numbers.py`). 248 = 108 після кроку 5 + 140 кроку 6 (112 у `tests/ingest/test_normalize.py` і 28 у `tests/core/test_numbers.py`). Розбивка до кроку 5: (Т1.1 … Т1.6; Т2.1 … Т2.19 з доповненнями — 23 тести; Т3.1 … Т3.8 з доповненнями — 11 тестів; Т4.1 … Т4.21 з доповненнями — 25 тестів і 22 тести `meters_value`; Т5.1 … Т5.8 з доповненнями — 21 тест).

## Що не перевірено і чому

- **Крок 14: Т14.3 (порт 18080 зайнятий) не виконано.** Тимчасовий слухач на порту заблокувала автоматична перевірка дозволів. Що скрипт зупиняється з кодом `up` і прибирає за собою, випливає з коду (`step`, `trap … EXIT`), запуском не доведено.
- **Крок 14: `check-clean-clone.sh` запущено лише з обхідними шляхами середовища** (`COMPOSE_FILE` із зовнішнім файлом; клон локальний, образи вже були на машині). На машині з доступом до Docker Hub і без проксі, а також на arm64, не запускалося. Це перевіряє кандидат.
- **Крок 14: розділ README про роботу з агентами і облік часу** містить лише заголовок і «Див. `docs/worklog.md`.»; два числа вносить оркестратор.
- **Крок 14: пошук `A-1` … `A-25` і зміст `docs/ASSUMPTIONS.md`** перевірено лічильником рядків і читанням; чи збігається кожне формулювання з аналізом слово в слово, звіряв очима, не скриптом.
- **Крок 13: сторінку перевірено вручну, не автотестом.** Т13.9 лише дивиться на структуру і тексти. Рендер перевірено один раз у Chrome (Playwright поза репозиторієм) на amd64: вигляд на телефоні, Safari і Firefox не перевірено. Вставку значень через `textContent` (захист від чужих ідентифікаторів) перевірено читанням коду, а не атакою на сторінку.
- **Крок 13: `load_all` на великому обсязі.** Обидві адреси, що читають усе (`/api/v1/birds`, `/api/v1/races`), рахують усі перегони на кожен запит; вимірювано лише на сезоні з чотирьох перегонів.

- **Крок 12: `check-platforms.sh` ні разу не дав код 0 на справжньому Docker Hub.** Реєстр відповів 429 на кожну команду; успішний шлях перевірено підставним `docker` (поза репозиторієм), який перенаправляє імена `python:…` і `postgres:…` на `mirror.gcr.io/library/…`. Маніфести дзеркала мають ті самі платформи (`linux/amd64`, `linux/arm64/v8`), але це не маніфест Docker Hub. Скрипт на чистій машині з доступом до Docker Hub перевіряє кандидат (перелік у `docs/MISSING.md`).
- **Крок 12: збирання для `linux/arm64` не виконувалося ні разу**: у середовищі немає емуляції (`Platforms: linux/amd64, linux/amd64/v2, linux/amd64/v3, linux/amd64/v4`), скрипт чесно дає `НЕ ПЕРЕВІРЕНО` і код 2. Це перевіряє кандидат на arm64.
- **Крок 12: збирання для `linux/amd64` усередині скрипта** запущено лише з додатковими прапорцями (`CHECK_PLATFORMS_BUILD_ARGS`) середовища; без них скрипт дає `ПРОВАЛ` (немає проксі всередині збирання). На чистій машині цього обхідного шляху не потрібно.
- **Крок 12: таблиця «перевірено запуском» у README** для amd64 каже «так» лише з обхідними шляхами збирання (`docs/05-environment.md`); чистий `docker compose up` без них не запускався.
- **Крок 11: усе запущено з обхідними шляхами середовища.** Додатковий файл compose (поза репозиторієм) тепер задає збирання з `network: host`, проксі й підміненим базовим образом також для сервісу `simulator`. Чистий `docker compose up` без цього перевіряє кандидат.
- **`run` без кінця перевірено на compose кілька хвилин** (три цикли, зупинка, перезапуск застосунку), а не годинами. Ріст бази від симулятора перевірено лише так: з другого циклу всі події — `duplicate`.
- **Т11.4 «процес завершується з кодом ≠ 0»** перевірено викликом `main(...)` у процесі тестів, а не окремим процесом.

- **`check-persistence.sh` запускав лише з обхідними шляхами середовища** (той самий додатковий файл compose). Крок 10 нових залежностей від образів не додає, але чистий `up` без цих шляхів перевіряє кандидат.
- **Скрипт лишає `db` і `app` запущеними** після успіху (спека кроку цього не забороняє); дані `CHK-` лишаються в томі `pgdata`.

- **Т9.6 не перезапускає процес.** Див. крок 9: новий пул і новий сервер у процесі тестів, а не новий контейнер `app`.
- **Одночасність у двох процесах.** Т7.10, Т7.11 і тест одночасних `race` запускають клієнтів потоками одного процесу проти одного сервера. Два окремі процеси `app` на одній базі приймання подій не перевірялися (за кроком 1 перевірено лише одночасний старт).

- **arm64**: не перевірено, у середовищі лише amd64 (`docs/05-environment.md`). Колеса `psycopg-binary` і `ruff`/`mypy` для arm64 запуском не перевірено.
- **Чистий запуск без особливостей середовища**: усе зібрано і запущено з обхідними шляхами з `docs/05-environment.md`: базовий образ `python:3.14.11-slim-trixie` підмінено через `additional_contexts` на `local/python-proxy:3.14.11-slim-trixie` (з сертифікатом проксі), збирання з `network: host` і `HTTPS_PROXY`. Додатковий файл compose лежить поза репозиторієм і підключається змінною `COMPOSE_FILE`; у репозиторій нічого з цього не потрапило. `docker compose up` без цих обхідних шляхів перевіряє кандидат.
- Образи `postgres:18.7-trixie` і `python:3.14.11-slim-trixie` — локальні копії з дзеркала `mirror.gcr.io`; завантаження з Docker Hub не перевірено.
- Перевірка готовності `app` має `interval: 2s`, `retries: 30` за специфікацією; старт повільніший за 60 с на повільній машині не перевірявся.

## Відступи від плану і специфікацій

0. **Маршрут `/races/{race_id:path}/results`** (крок 8). Архітектура, розділ 9.2, пише `/races/{race_id}/results`. Конвертер `path` у Starlette потрібен, щоб `race_id` зі скісною рискою (Р-5: ідентифікатор — будь-який рядок 1–255 символів) не давав 404 «немає маршруту». Для звичайних `race_id` поведінка та сама. Перевіряє `test_a_race_id_with_a_slash`.

1. **Сигнатура `create_app`.** Специфікація (розділ 3, п. 8) каже `create_app(storage)`, архітектура (розділ 9.1) — `create_app(storage, static_dir)`. Документи суперечать; за порядком старшинства діє специфікація. Крок 13 лишив `create_app(storage)`: сторінка лежить у `pigeon/static/index.html` поряд з кодом, її шлях знаходиться від `web.py`; тести параметра не потребують.
2. **Т1.1: червоний стан** — див. вище (404 замість відмови зʼєднання). Поведінки це не змінює.
3. **`.dockerignore`**: у специфікації його немає. Додано, щоб не передавати в контекст збирання `.git`, `docs`, `scratch`. Поведінки не змінює.
4. **`pigeon/schema.sql`** містить лише коментар: таблиці належать кроку 7 (план, крок 1, п. 6: «Сутність у базі. Не потрібна»), а механізм (`apply_schema` під `pg_advisory_xact_lock`, читання файлу, `schema_error`) уже є і перевірений вручну. Автотеста, що схема створюється, немає, бо створювати поки нічого.
5. **`simulator/`** (крок 1). `Dockerfile` не копіював `simulator/`, а `mypy` не перевіряв його, бо пакета ще не було. Крок 11 додав `COPY simulator/`, `simulator/ruff.toml`, `simulator` у `files` mypy і сервіс `simulator` у compose; `APP_URL` у `tests` додав крок 10.
6. **Т7.15 зелений лише разом з кроком.** Тест спершу надсилає подію через HTTP, тож у червоному запуску падає на 404, а не на схемі; сама схема (первинний ключ) перевіряється його другою половиною після реалізації. Окремої мутації «без унікальності» я не робив: без неї `ON CONFLICT (timer_id, seq)` просто не працює.
7. **Коміт-хеш у звіті** записується окремим комітом після кроку (див. вище): без `--amend` інакше не можна.
8. **Сервіс `simulator`: `entrypoint` і `command`.** Специфікація (розділ 5) пише `command: ["python", "-m", "simulator", "run"]`, а план (крок 11) викликає `docker compose run --rm -e SIM_INTERVAL_MS=0 simulator once`. З одним `command` слово `once` замінило б усю команду. Зроблено `entrypoint: ["python", "-m", "simulator"]`, `command: ["run"]`: обидві вимоги виконано.
9. **`main(argv, environ, season_path)`.** Архітектура (розділ 9.1) пише `main(argv) -> int`; два додаткові параметри мають значення за замовчуванням (`os.environ`, `simulator/season.json`) і потрібні лише тестам (Т11.4, налаштування).
10. **`cycle_plan(events, seed)` приймає список пар (подія, `late`)**, тобто результат `generate`, а не список подій: так він знає групи (архітектура, розділ 9.1, пише `events` без уточнення).
11. **Додаткові рядки журналу `SIM CYCLE n=… events=… accepted=… duplicate=… conflict=… rejected=…`** і код виходу 2 для помилки налаштувань, файлу сезону і аргументів (`SIM ERROR …`). План їх не називає; без `SIM CYCLE` Т11.12 («жодної відповіді `accepted`») не можна перевірити зсередини. Номер циклу 1 у режимі `once` дає зерно `SIM_SEED + 1`.

12. **Крок 12, Т12.4: файла сторінки ще немає** (його створює крок 13). Негативний тест виконано на тимчасовому `pigeon/static/index.html`; скрипт шукає адреси в усьому `pigeon/` і `simulator/`, тож сторінку, яка зʼявиться, охопить без змін.
13. **Крок 12: змінна `CHECK_PLATFORMS_BUILD_ARGS`.** План її не називає. Скрипт додає її вміст до кожної команди `docker buildx build`; порожня за замовчуванням, у репозиторії про середовище нічого не сказано. Без неї перевірити збирання в цьому середовищі неможливо.
14. **Крок 12: до самоперевірки додано шість випадків** понад Т12.1, Т12.6 і Т12.7 плану (список вище); два з них перевіряють порядок правил Т12.6, якого шість текстів плану не перевіряють.
15. **Крок 12: дві команди реєстру на образ** (`imagetools inspect` і `pull` за Т12.5): у разі 429 скрипт друкує по два рядки `НЕ ПЕРЕВІРЕНО` на образ, тож підсумок «не перевірено 4» для двох образів (плюс одна відсутня емуляція). Код виходу це не змінює.
16. **Крок 12: збирання без `--target`**: збирається остання ціль `Dockerfile` (`test`, вона містить `runtime`), тож обидві цілі покрито однією командою на платформу.
17. **Крок 12: дайджести образів** (`@sha256:…`, специфікація, розділ 7, п. 5, «`coder` може додати») не додавалися: це змінило б `compose.yaml` і `Dockerfile` понад план, а реєстр у цьому середовищі недоступний.
18. **Крок 13: `ranked` у `pigeon/core/protocol.py`.** Архітектура називає `to_protocol` єдиним місцем сортування, а `/api/v1/races/{id}` мусить віддавати `finished` у «порядку протоколу». Щоб не було другого сортування, порядок винесено в `ranked(outcome)`; `to_protocol` його викликає. Поведінка `to_protocol` не змінилася (тести кроку 5 зелені без змін).
19. **Крок 13: запис часу і `flight_seconds`.** План каже «дробова частина додається лише коли вона не нульова», не уточнюючи довжини. Виводяться лише значущі цифри (`.25Z`, не `.250000Z`); `flight_seconds` пишеться з цілих мікросекунд як число без нулів у кінці (`7500`, `3600.25`).
20. **Крок 13: форма `anomalies` в API.** План не називає полів. Кожна аномалія: `kind`, `ring`, `timer_id`, `segment_start_seq` (поля ядра, відсутнє значення — `null`); сторінка вибирає за ними текст. Для записів не `finished` відповідь містить лише `ring`, `loft_id`, `status`, як сказано в плані.
21. **Крок 13: `release_at` у `races` птаха** записано рядком часу, а не мікросекундами: так його читає і сторінка. План поля `release_at` перегонів птаха називає без формату.
22. **Крок 14: Т14.3 не виконано** (див. вище). Решта кроку виконана як у плані.
23. **Крок 14: приклад у README.** План каже «приклад `curl` для `GET`». Додано також цикл, що надсилає 36 подій із `tests/fixtures/fa.jsonl`, бо без подій `GET /races/R1/results` дає лише 404.

## Спрощення

- `check-clean-clone.sh` клонує локально (`git clone <корінь>`), тож образи, уже завантажені на машині, використовуються повторно, і це не «чиста машина». Межа: перевірка того, що весь код і файли, потрібні для запуску, є в git. Замінити: клон з віддаленого репозиторію на машині без кешу образів, коли він з'явиться.
- Назва проєкту compose `pigeon-clean-clone` фіксована, на початку скрипт робить `down -v` цього проєкту і не вважає його помилку фатальною. Межа: два одночасні запуски скрипта зіткнуться (вони й так зіткнулися б на порту 18080).
- `docs/ASSUMPTIONS.md`: «що вирішили» і «ризик» стислі до одного речення-двох; повні варіанти, приклади й числа лишаються в `docs/01-analysis.md` і `docs/02-plan.md`. Межа: рядок не замінює розбір. Замінити: посилання на розділ, якщо рядок почне розходитися з джерелом.
- `season_reliability` для кожних перегонів викликає `compute_race` зі всіма подіями таймерів і заново будує класи кілець для кожного нового кільця. Межа: клуб із десятками перегонів і сотнями птахів (обсяг із розділу 6.2 аналізу). Замінити: кеш перед ядром із ключем «найбільший `received_at`», коли `/api/v1/birds` стане повільним (архітектура, розділ 12, п. 1).
- `PostgresStorage.load_all` читає всі таблиці цілком у пам'ять. Межа: той самий обсяг. Замінити читанням по перегонах або кешем разом із попереднім пунктом.
- Сторінка завантажує три адреси при відкритті і не оновлюється сама. Межа: оновити можна перезавантаженням; напис «станом на» про це каже. Замінити опитуванням, якщо знадобиться «жива» таблиця.
- Сторінка не має ні таблиць стилів для друку, ні пагінації. Межа: сотні рядків птахів, десятки перегонів (`E-2`: оформлення мінімальне).

- `check-persistence.sh` у кожному кроці друкує лише назву кроку й код виходу; очікуване й фактичне друкує pytest (повідомлення `assert_expected`). Межа: два перегони й дві події; для більшого сценарію друкувати різницю самим скриптом.
- `check-persistence.sh` додає `--build` до `up` і до першого `run` (специфікація, розділ 3, п. 11, його не має): щоб перевірка не пройшла на застарілому образі. Межа: кеш шарів робить збирання миттєвим; прибрати, якщо збирання почне заважати.

- `load_race_context` читає всі `ring_replacements` і всі `power_on`/`clock_check` таймерів, що мають захід цих перегонів, без звуження за `seq` (архітектура, розділ 11, п. 2). Межа: історія таймера за кілька сезонів — тисячі рядків, а всіх замін — сотні. Замінити вибіркою замін за класами кілець, якщо їх стане на порядки більше.
- `GET /races/{race_id}/results` кожен раз рахує наново, кешу немає (за планом). Межа: перегони з сотнями записів; кеш додавати лише після вимірювання (і з урахуванням, що результат залежить від подій інших перегонів — годинника таймерів і замін).

- `append` не обмежує розмір тіла і вставляє записи `race` через `executemany` в одній транзакції. Межа: 20 000 записів перевірено, `statement_timeout` 5 с; замінити (обмежити тіло, вставляти пачками), якщо перегони зростуть на порядок.
- `number_key` рахує порядок числа через `Decimal` зі своїм контекстом, щоб показник степеня будь-якої довжини не потрапляв під межу 4300 цифр у `int()`. Межа: ключ — кортеж із тексту значущих цифр, тож порівняння метрів із 100 000 цифр лінійне; замінити, якщо метрів буде багато.
- `content_of` для `ring_replaced` повертає порожній кортеж: ключ — увесь вміст, конфлікту бути не може (Р-11). Межа: працює, доки в події немає полів поза ключем.
- Для `power_on` у вміст входить розібраний `clock` (буквальне читання Р-11: `type`, `clock`, `true_time`, `race_id`, `ring`). Тож повтор `power_on` з іншим `clock` — конфлікт, хоча в розрахунку цей `clock` не вживається (`A-24`). Межа: так сказано в плані; змінити, якщо кандидат вирішить інакше.
- `GET /api/v1/conflicts` віддає всі рядки без сторінок і ліміту. Межа: конфліктів мало (аномалія відправника); додати ліміт, якщо вони стануть звичайними.
- Журнальні значення з ідентифікаторів відправника беруться в лапки (JSON), якщо містять щось, крім `A-Za-z0-9_.:#/-`, щоб символ нового рядка не розбив рядок журналу. Межа: рядок журналу для звичайних ключів збігається з прикладом архітектури (`key=T1#1`).
- `received_at` у `ConflictRow` — текст від `to_char` у UTC з мікросекундами, без перетворення в Python. Межа: лише для показу.

- `PostgresStorage.ping` ловить `psycopg.OperationalError` і `PoolTimeout`: цього досить для 503 за Р-9. Інші помилки бази (`psycopg.Error` поза `OperationalError`) дають 500 за загальним обробником. Межа: коли кроки 7, 8 додадуть запити, може знадобитися розширити перелік; умова заміни — тест на 503 для нового запиту.
- Лічильник очікування бази — прості спроби щосекунди до 60 с без експоненційної затримки. Межа: одна база в локальній мережі compose; замінити, якщо база стане віддаленою.
- Ключ `pg_advisory_xact_lock` — довільна константа `7243001`. Межа: одна база на один застосунок; замінити, якщо в тій самій базі зʼявиться інший застосунок з advisory-замками.
- Журнал: один рядок `рівень код ключ=значення` через `logging` без структурованого формату. Межа: достатньо для `docker compose logs`; замінити на JSON-журнал, якщо потрібен збір журналів.
- Обробник `Exception` пише в журнал стек (`log.error(..., exc_info=exc)`); код 500 і тіло `{"status":"error"}` перевірено запуском (контрольний прогін А: відповідь 500), а рядок журналу зі стеком окремо не дивився. За документацією Starlette `ServerErrorMiddleware` після відповіді піднімає виняток далі, тож стек, імовірно, потрапляє в журнал і від `uvicorn` (не перевірено). Тест на журнал план не вимагає (розділ «Не робимо»).
- `access_log=False` у uvicorn: перевірка готовності б'є в `/healthz` щодві секунди і засмічувала б журнал. Рядки про відхилення (Р-10) пише застосунок сам. Межа: немає журналу всіх запитів; увімкнути, якщо знадобиться діагностика.
- `true_time` на кожен виклик заново проходить усі події таймера (O(n) на захід) і не будує індексу. Межа: події одного таймера за сезон, сотні, а не мільйони. Замінити на відсортований список і бінарний пошук, якщо вимірювання покаже, що розрахунок перегонів повільний.
- Подія `clock_check` без `clock` або `true_time` мовчки не береться до уваги. У базі такої немає (обмеження схеми кроку 7), тож це лише захист від винятку в чистій функції. Межа: працює, поки схема тримає обмеження; якщо такі події колись зʼявляться, їх треба відхиляти в `normalize`, а не ігнорувати тут.
- `class_of` на кожен виклик будує список сусідства з усіх замін (O(n)). Межа: заміни кілець — одиниці на птаха, сотні за сезон. Замінити на об'єднання множин (union-find), побудоване один раз, якщо `compute_race` або `season_reliability` викликатимуть його для тисяч птахів.
- `compute_race` для кожного запису проходить усі заходи перегонів і викликає `true_time` для кожного кандидата заново (O(записи × заходи)). Межа: перегони з десятками тисяч записів; замінити на індекс заходів за кільцем і кеш `true_time` за (`timer_id`, `seq`).
- Запис без відстані в `distances` (відсутній ключ `loft_id`) і запис із неприйнятним текстом числа дають `no_distance` однаково; різниці немає в плані. Межа: поки `normalize` (крок 6) гарантує коректний токен, друга гілка недосяжна.
- `meters_value` приймає лише граматику JSON-числа, а інший текст повертає `None` (тобто `no_distance`), а не кидає виняток. Межа: токени приходять із бази, де їх обмежує `CHECK` (крок 7); замінити на виняток, якщо захочеться голосної відмови для зіпсованих даних.
- Захід без `clock` у `compute_race` мовчки не береться. Межа: `normalize` вимагає `clock` для `arrival`; ця гілка — лише захист від винятку.
- `render_json` — власний серіалізатор (лише словники, послідовності, `Token` і скаляри через `json.dumps`), потрібний, щоб токен `1250.00` пройшов у текст без перетворення на число. Межа: достатньо для відповідей протоколу й `/api/v1/`; не обробляє `float`/`Decimal` зі своїм форматом (їх у ядрі немає) і не виявляє циклів. Замінити, якщо відповіді міститимуть інші типи.
- `to_protocol` сортує весь список у памʼяті. Межа: записи одних перегонів (сотні). Замінити не потрібно, доки перегони не мають мільйонів записів.
- `normalize` повертає перше знайдене порушення (порядок полів як у таблиці плану: ідентифікатори, `seq`, часи), а не всі. Межа: 400 каже про одну причину (Р-9); замінити, якщо відправникові знадобиться повний перелік.
- Попередження `time_truncated_to_microseconds` видається, коли в дробовій частині понад шість цифр, навіть якщо відкинуті цифри — нулі (буквальне читання Р-4). Межа: дає зайве попередження на `.1234560`, інформації не губить; замінити, якщо попередження мають бути лише при реальній втраті.
- Глибоко вкладений JSON (100000 рівнів) дає `RecursionError` у `json.loads`, який ловиться як `invalid_json`. Межа: захист від падіння, не обмеження розміру тіла; обмеження розміру тіла план не вимагає.
- `-0` як числовий ідентифікатор стає `"0"` (ціле число 0); у плані такого випадку немає. Межа: впливає лише на ідентифікатор, записаний від'ємним нулем.
- `Normalized` і `Invalid` лежать у `pigeon/core/model.py` (так вимагає архітектура, щоб `storage` не імпортував `ingest`), а `pigeon/ingest.py` їх реекспортує. Межа: реекспорт потрібен лише тестам і `service`.

- Симулятор не обмежує кількість повторів надсилання (так сказано в плані): якщо застосунок ніколи не відповість, цикл не завершиться. Межа: `once` у `check-simulator.sh` тоді висить; обмеження часу додати, якщо скрипт запускатимуть автоматично.
- Самоперевірка за кожним `GET` без повторів: тимчасова помилка мережі між циклом і перевіркою дає `SIM CHECK FAIL`, а наступний цикл це виправляє (режим `run`). Межа: режим `once` у такому випадку віддає код 1; повторити перевірку, якщо це заважатиме.
- `generate` ловить `KeyError`, `TypeError`, `AttributeError`, `ValueError` і повідомляє `malformed_season`, не вказуючи поле. Межа: сезон один, файл маленький; уточнювати повідомлення, якщо сезонів стане багато.
- Час у генераторі — `datetime` (рік 2000 … 2030) без мікросекунд; Р-3 (цілі мікросекунди) стосується ядра застосунку, а симулятор не залежить від нього. Межа: події сезону з роками поза 1 … 9999 і з дробовими секундами генератор не підтримує.
- `cycle_plan` бере повтор події з імовірністю 0,2 один раз після події; подвійного повтору немає. Межа: за планом «та сама подія ще раз»; більше повторів — змінити цикл.

- `check-platforms.sh` розбирає `compose.yaml` через `sed` за відступом (`    image:`), а не справжнім розбирачем YAML: у плані лише Docker і `sh`. Межа: працює для виводу `docker compose config`, де відступи нормалізовані; замінити, якщо зʼявляться сервіси з `image:` на іншому рівні (наприклад, розширення).
- Розбір `FROM` не вміє `FROM --platform=…` (скрипт тоді друкує `ПРОВАЛ` і не вгадує). Межа: у репозиторії таких рядків немає; замінити, якщо зʼявляться.
- Пошук зовнішніх адрес лише за шаблоном `https?://` без пробілів, лапок, `<`, `>` і `)`: адреси, складені з частин у коді, він не знайде. Межа: ловить буквальні адреси, а не динамічні; замінити перевіркою мережі в тесті, якщо потрібно більше.
- Помилку збирання класифікує лише за рядками `ERROR` кінця виводу (429 → «не перевірено», решта — провал): хеші в повному журналі могли б скидатися на `503`. Межа: нестійкі збої мережі всередині збирання дадуть `ПРОВАЛ`; повторити запуск.

## Підсумкова перевірка після доопрацювання (запуск 11)

Виконано на коміті `c3b8734` (після нього лише цей звіт). Усі запуски з обхідними шляхами середовища (`docs/05-environment.md`). Додатковий файл compose поза репозиторієм цього разу задає збирання з `network: host`, проксі й підміною базового образу для `app`, `tests` і `simulator` (у файлі, яким користувалися раніше, не було `simulator`, тому перший запуск `check-clean-clone.sh` зупинився на збиранні образу симулятора: `SSL: CERTIFICATE_VERIFY_FAILED` усередині збирання; це особливість середовища, не код).

| Що | Команда | Фактичний вивід |
|---|---|---|
| усі тести і статичні перевірки | `./scripts/test.sh` | код 0; ruff `All checks passed!`; mypy `Success: no issues found in 40 source files`; pytest `428 passed, 2 deselected in 60.29s` (407 + 21) |
| чистий клон: `up`, тести, симулятор | `./scripts/check-clean-clone.sh` (з додатковим файлом для `simulator`) | `428 passed, 2 deselected in 63.51s`, `SIM CHECK PASS races=4`, `check-clean-clone: OK`, код 0 |
| дані переживають `down` і `up` | `./scripts/check-persistence.sh` | `check-persistence: OK`, код 0 |
| симулятор | `./scripts/check-simulator.sh` | `SIM CYCLE n=1 events=45 accepted=0 duplicate=45 conflict=0 rejected=0`, `SIM CHECK PASS races=4`, код 0 |
| `up`, `down`, повторний `up` | `docker compose up -d --wait`, `down`, `up -d --wait`, `down` | коди 0; після повторного `up` `app` і `db` `(healthy)`, `simulator` `Up`; `GET /healthz` → `{"status":"ok"}` |
| платформи, самоперевірка | `./scripts/check-platforms.sh --self-test` | код 0 |
| подія з дефекту ревʼю і межа тіла на живому застосунку | див. «Відповідь на блокувальний дефект 1» | 400 за 0,021 с; 413; читання 0,010 / 0,013 / 0,018 с |

Кількість тестів: 428 = 407 + 21 (В4-1: 3; В4-2: 2; В4-3: 1; В4-4: 3; В4-5: 1; В4-6: 2; В4-7: 2; В4-8: 1; В4-9: 6). В4-10 і В4-11 перевіряються командами (Т14.6, Т14.5), pytest-тестів не додають. Повний `./scripts/check-platforms.sh` (з образами Docker Hub і arm64) у цьому запуску не повторювався: у попередніх запусках він давав код 2 лише через 429 і відсутність емуляції arm64.

### Що не перевірено в запуску 11

- arm64 і чистий `docker compose up` без обхідних шляхів середовища: як і раніше, це перевіряє кандидат на своїй машині.
- Т14.3 (порт 18080 зайнятий) не виконувався, як і раніше.
- Повний час запиту зі ста мегабайтним тілом і вичерпання памʼяті не перевірялися: межа 1 048 576 байт перевірена на тілі 1 048 577 байт, з `Content-Length` і частинами.
- Сторінка в браузері не відкривалась: у цьому запуску сторінка не змінювалась.

### Відступи і спрощення запуску 11

- `format_moment` у `pigeon/core/moments.py` користується `datetime` і `timedelta` (перенесено `_time` без змін, як вимагає В4-9). Р-3 каже, що бібліотечні типи дати в ядрі не вживаються для розрахунку; тут вони лише форматують ціле число в текст, а розрахунок їх, як і раніше, не вживає. Межа: діапазон від 0001 до 9999 року, той самий, що в Р-3. Замінити власним переведенням днів у дату, якщо знадобиться вимога «жодного `datetime` у ядрі».
- `RingIndex` запамʼятовує клас для кожного кільця класу, але не обʼєднує класи при зміні замін: його створюють на один виклик над незмінним списком замін. Межа: список замін не змінюється протягом виклику.
- Перевірка `Content-Length` у `_read_body` порівнює довжину цифр, а не `int()`, щоб заголовок з тисячами цифр не міг викликати помилку перетворення. Нецифровий заголовок відхиляє сервер (`h11`) ще до обробника.
- Тест Т7.22 надсилає тіло у 1 МіБ кілька разів; тест триває частки секунди, але на повільній машині може відчутно додати часу до повного прогону.


## Доопрацювання: права файлів у образі

Запуск 12. Підстава: перевірка на машині кандидата 14 грудня 2026 (`docs/worklog.md`), завдання В5-1 … В5-4 з розділу «Спроба 5: права файлів у образі» у `docs/02-plan.md`, підрозділ «Спроба 5» у `docs/03-tech-spec.md`. Усі запуски з обхідними шляхами середовища (`COMPOSE_FILE=compose.yaml:<додатковий файл поза репозиторієм>`, `docs/05-environment.md`). Скрипт `check-clean-clone.sh` працює лише на закоміченому дереві, тому звіт про В5-1 … В5-4 дописано окремим комітом після них; хеші нижче — коміти самих завдань.

Змінені файли: `scripts/check-clean-clone.sh` (В5-1), `Dockerfile` (В5-2), `README.md` (В5-3), `docs/MISSING.md` (В5-4).

### В5-1. `check-clean-clone.sh`: клон з `umask 077`, перевірка прав, видалення образів (Т14.7, Т14.8)

Зроблено за «Точними рядками» плану: клон з `umask 077`; обидва `down -v --remove-orphans` дістали `--rmi local`; змінна `perm_check`; кроки `права файлів у контейнері app` і `права файлів в образі tests`; два речення в заголовку скрипта. `sh -n` без зауважень.

Червоний запуск Т14.7 (скрипт із В5-1, `Dockerfile` ще без `chmod`; `./scripts/check-clean-clone.sh`), код 1:

```
check-clean-clone: ==> git clone (umask 077)
check-clean-clone: ==> docker compose up -d --wait
 Container pigeon-clean-clone-app-1 Error dependency app failed to start
dependency failed to start: container pigeon-clean-clone-app-1 exited (1)
check-clean-clone: команда 'docker compose up -d --wait' завершилась з кодом 1
```

Т14.8 після В5-1: `docker images --format '{{.Repository}}' | grep -c '^pigeon-clean-clone-'` → `0` (прогін завершився з кодом 1, образів не лишилося). Червоний стан Т14.8 відтворено на старому скрипті (коміт `b51b485`, копія репозиторію поза робочою папкою): прогін дав код 0 і `check-clean-clone: OK`, а після нього лишилися `pigeon-clean-clone-tests`, `pigeon-clean-clone-simulator`, `pigeon-clean-clone-app`. Їх видалено вручну.

Хеш коміту: `5eb0a0c` (`Fix V5-1: …`).

### В5-2. `Dockerfile`: `RUN chmod -R u=rwX,go=rX /srv` у двох етапах (Т14.7)

Два рядки і коментар перед першим, точно за планом; решта файла не змінилася.

Зелений запуск Т14.7 (`./scripts/check-clean-clone.sh`), код 0:

```
check-clean-clone: ==> git clone (umask 077)
check-clean-clone: ==> docker compose up -d --wait
check-clean-clone: ==> права файлів у контейнері app
check-clean-clone: ==> ./scripts/test.sh
All checks passed!
Success: no issues found in 40 source files
====================== 428 passed, 2 deselected in 55.90s ======================
check-clean-clone: ==> права файлів в образі tests
check-clean-clone: ==> ./scripts/check-simulator.sh
SIM CHECK PASS races=4
check-clean-clone: OK
```

Після обох кроків перевірки прав у виводі немає рядків (крім виводу самого compose про контейнер). Образів `pigeon-clean-clone-*` після прогону немає (0).

Перевірки з плану для В5-2 у робочій папці (на коміті `9c2d8a3`):

| Що | Команда | Результат |
|---|---|---|
| усі тести | `./scripts/test.sh` | код 0; `All checks passed!`; `Success: no issues found in 40 source files`; `428 passed, 2 deselected in 55.31s` |
| дані переживають `down` і `up` | `./scripts/check-persistence.sh` | `check-persistence: OK`, код 0 |
| платформи, без прапорців середовища | `./scripts/check-platforms.sh` | код 1: `ПРОВАЛ: збирання ./Dockerfile для linux/amd64 … pip install … exit code: 1` (усередині збирання немає проксі; це не `chmod`: збій на `pip install`, до нього) |
| платформи, з прапорцями збирання середовища | `CHECK_PLATFORMS_BUILD_ARGS="--network host --build-arg HTTPS_PROXY=… --build-context python:3.14.11-slim-trixie=docker-image://local/python-proxy:3.14.11-slim-trixie" ./scripts/check-platforms.sh` | код 2, не 1: `OK: збирання ./Dockerfile для linux/amd64`, `провалів 0, не перевірено 5` (429 від Docker Hub і немає емуляції arm64) |
| права в запущеному `app` | `docker compose exec -T app sh -c 'id -u; find /srv ! -user root -o -perm /022 \| wc -l; echo x >> /srv/pigeon/__init__.py'` | `65534`, `0`, `Permission denied` |

Сама перевірка прав здатна падати (запуск на образі `app`): звичайний образ — код 0; файл 666 під `/srv` — код 1 і рядок `/srv/x`; запуск від root — код 1 і `процес працює від root`.

Хеш коміту: `9c2d8a3` (`Fix V5-2: …`).

### В5-3. README (Т14.9)

Рядок про `check-clean-clone.sh` у таблиці «Тести й перевірки» і абзаци «Права файлів у робочій папці» та про `check-platforms.sh` на машині кандидата в розділі «Перевірено запуском» — дослівно за планом. Рядок `arm64` таблиці платформ не змінено («ні»).

Перевірка Т14.9: `grep -c "umask 077" README.md` → `2`; `grep -c "Права файлів у робочій папці" README.md` → `1`.

Хеш коміту: `c536455` (`Fix V5-3: …`).

### В5-4. `docs/MISSING.md` (Т14.9)

Перший пункт («arm64») замінено текстом плану, до другого додано речення про код 0 на машині кандидата; третій пункт не змінено. У пункті про arm64 є посилання на `docs/02-plan.md`, спроба 5.

Хеш коміту: `835cf23` (`Fix V5-4: …`).

### Підсумкова перевірка після запуску 12

Виконано на коміті `835cf23` (після нього лише цей звіт). З обхідними шляхами середовища.

| Що | Команда | Фактичний вивід |
|---|---|---|
| усі тести і статичні перевірки | `./scripts/test.sh` | код 0; `All checks passed!`; `Success: no issues found in 40 source files`; `428 passed, 2 deselected in 55.27s` |
| чистий клон з `umask 077` | `./scripts/check-clean-clone.sh` | код 0; кроки перевірки прав без рядків; `428 passed, 2 deselected in 56.61s`; `SIM CHECK PASS races=4`; `check-clean-clone: OK`; образів `pigeon-clean-clone-*` після прогону 0 |
| дані переживають `down` і `up` | `./scripts/check-persistence.sh` | `check-persistence: OK`, код 0 |
| симулятор | `./scripts/check-simulator.sh` | `SIM CYCLE n=1 events=45 accepted=0 duplicate=45 conflict=0 rejected=0`, `SIM CHECK PASS races=4`, код 0 |
| `up`, `down`, повторний `up` | `docker compose up -d --wait`, `down`, `up -d --wait`, `down` | усі коди 0; після повторного `up` `app` і `db` `(healthy)`, `simulator` `Up`; `GET /healthz` → `{"status":"ok"}` |
| платформи, самоперевірка | `./scripts/check-platforms.sh --self-test` | код 0 |

Кількість тестів не змінилася: 428 (pytest-тестів у В5-1 … В5-4 немає, Т14.7 … Т14.9 — запуски й `grep`).

### Що не перевірено в запуску 12

- Збирання виправленого `Dockerfile` для `linux/arm64` і `docker compose up` на arm64: у середовищі немає емуляції. Це повторює кандидат (`docs/MISSING.md`).
- Чистий запуск без обхідних шляхів середовища (проксі, дзеркало образів): як і раніше, на машині кандидата.
- Повний `./scripts/check-platforms.sh` дає код 2 (429 від Docker Hub, немає емуляції arm64); без прапорців збирання середовища — код 1 через `pip install` усередині збирання без проксі.
- Збирання старим збирачем (`DOCKER_BUILDKIT=0`) і робоча папка з правами 666 і 777 (перевірено планувальником) у цьому запуску не повторювалися; перевірка прав здатна падати перевірена лише на трьох випадках вище.

### Відступи від плану і специфікацій (запуск 12)

- Суперечність тексту плану з журналом. План (В5-3, В5-4) називає запуск 14 грудня на машині кандидата «першою спробою» і каже, що `docker compose up` на arm64 «ще не пройшов»; рядок `arm64` таблиці README лишається «ні». Останній рядок журналу `docs/worklog.md` за 14.12, 11:01–11:12 повідомляє про другий запуск кандидата на коміті `abcbea9` (клон з файла-пакунка, без обхідних шляхів): `docker compose up -d --wait` код 0, `/healthz` ok, `./scripts/test.sh` код 0 (428 passed), `down` код 0. Тексти плану внесено в README і `docs/MISSING.md` без змін; рядок `arm64` таблиці README і пункт про arm64 в `docs/MISSING.md` має уточнити оркестратор за журналом.
- Для запуску `check-platforms.sh` у цьому середовищі потрібні прапорці збирання (`CHECK_PLATFORMS_BUILD_ARGS`), інакше код 1 не від `chmod`; у репозиторії про них нічого немає.

### Спрощення (запуск 12)

Нових немає: рядки взято з плану дослівно. Відомі межі, що з них випливають: `perm_check` не знаходить файлів, права яких змінюють уже після збирання (не потрібно: образ незмінний); скрипт перевіряє `/srv`, а не весь образ.

## Доопрацювання: залежності від машини рецензента

Запуск 13. Підстава: третє ревʼю коду (`docs/06-code-review-3.md`), рішення кандидата (`docs/04-decisions.md`, розділ «Після третього ревʼю коду»), завдання В6-1 … В6-6 з розділу «Спроба 6: залежності від машини рецензента» у `docs/02-plan.md`, підрозділ «Спроба 6» у `docs/03-tech-spec.md`. Усі запуски з обхідними шляхами середовища (`COMPOSE_FILE=compose.yaml:<додатковий файл поза репозиторієм>`, `docs/05-environment.md`). `check-clean-clone.sh` працює лише на закоміченому дереві, тому кожне завдання закомічено до його прогону, а цей розділ звіту дописано окремим комітом після В6-6; хеші нижче — коміти самих завдань. Скрипт скрізь запускався як `./scripts/check-clean-clone.sh`, вивід нижче скорочено до рядків кроків і значущих рядків.

Змінені файли: `scripts/check-clean-clone.sh` (В6-1), `.gitattributes` (новий, В6-2), `compose.yaml` (В6-3), `.dockerignore`, `.gitignore` (В6-4), `README.md` (В6-5), `docs/MISSING.md` (В6-6).

### В6-1. `check-clean-clone.sh`: клон з `core.autocrlf=true` у папці `клуб 'Голуби'`, файли поза git, нові кроки (Т14.10 … Т14.12)

Зроблено за «Точними рядками» плану: п'ять рядків заголовка; `clone="$tmp/клуб 'Голуби'"`; клон з `umask 077` і `-c core.autocrlf=true`; функції `eol_check` і `name_check` та кроки `закінчення рядків у клоні`, `назва проєкту з compose.yaml`; сім файлів поза git з нетекстовими байтами; `srv_check` замість `perm_check` (шукає ще й `._*` та `.DS_Store`); кроки `вміст /srv у контейнері app` і `вміст /srv в образі tests`. `sh -n` без зауважень.

Червоний стан (код 1; у виводі 129 рядків із `w/crlf`, показано початок і кінець):

```
check-clean-clone: ==> git clone (umask 077, core.autocrlf=true)
check-clean-clone: ==> закінчення рядків у клоні
i/lf    w/crlf  attr/                 	.claude/agents/analyst.md
i/lf    w/crlf  attr/                 	.claude/agents/architect.md
…
i/lf    w/crlf  attr/                 	tests/support.py
check-clean-clone: команда 'закінчення рядків у клоні' завершилась з кодом 1
```

Це стан, який план описує для В6-1 (код 1 на кроці `закінчення рядків у клоні`, 129 рядків `w/crlf`).

Хеш коміту: `c545364` (`Fix V6-1: …`).

### В6-2. `.gitattributes` (Т14.10)

Файл із двох рядків за планом: коментар і `* text=auto eol=lf`.

Стан після коміту (`./scripts/check-clean-clone.sh`), код 1, крок `закінчення рядків у клоні` пройдено, далі:

```
check-clean-clone: ==> git clone (umask 077, core.autocrlf=true)
check-clean-clone: ==> закінчення рядків у клоні
check-clean-clone: ==> назва проєкту з compose.yaml
project name must not be empty
check-clean-clone: команда 'назва проєкту з compose.yaml' завершилась з кодом 1
```

Хеш коміту: `7cf6bb5` (`Fix V6-2: …`).

### В6-3. `compose.yaml`: `name: pigeon-club` (Т14.11)

Новий перший рядок файла, решта без змін.

Стан після коміту, код 1, обидва перші нові кроки пройдено, `up -d --wait` пройшов, далі:

```
check-clean-clone: ==> docker compose up -d --wait
 … Container pigeon-clean-clone-simulator-1 Healthy
check-clean-clone: ==> вміст /srv у контейнері app
/srv/simulator/._season.json
/srv/pigeon/.DS_Store
/srv/pigeon/._web.py
/srv/pigeon/core/._race.py
check-clean-clone: команда 'вміст /srv у контейнері app' завершилась з кодом 1
```

Рівно чотири шляхи, як у плані. Образів `pigeon-clean-clone-*` після цього прогону 0.

Хеш коміту: `c1628fb` (`Fix V6-3: …`).

### В6-4. `.dockerignore` і `.gitignore` (Т14.12)

У кінець `.dockerignore` додано `**/._*` і `**/.DS_Store`, у кінець `.gitignore` — `._*`; решта файлів без змін.

Зелений стан (`./scripts/check-clean-clone.sh`), код 0:

```
check-clean-clone: ==> git clone (umask 077, core.autocrlf=true)
check-clean-clone: ==> закінчення рядків у клоні
check-clean-clone: ==> назва проєкту з compose.yaml
check-clean-clone: ==> docker compose up -d --wait
check-clean-clone: ==> вміст /srv у контейнері app
check-clean-clone: ==> ./scripts/test.sh
All checks passed!
Success: no issues found in 40 source files
====================== 428 passed, 2 deselected in 51.61s ======================
check-clean-clone: ==> вміст /srv в образі tests
check-clean-clone: ==> ./scripts/check-simulator.sh
SIM CYCLE n=1 events=45 accepted=0 duplicate=45 conflict=0 rejected=0
SIM CHECK PASS races=4
check-clean-clone: OK
```

Обидва кроки перевірки `/srv` без рядків. `docker images --format '{{.Repository}}' | grep -c '^pigeon-clean-clone-'` → `0`.

Хеш коміту: `eda5b8c` (`Fix V6-4: …`).

### В6-5. README (Т14.13)

Тексти плану внесено дослівно: розділ «Запуск» (том `pigeon-club_pgdata`, назва проєкту, другий клон, старий том), клітинка «що робить» рядка `check-clean-clone.sh`, абзац «Властивості робочої папки» після абзацу «Права файлів у робочій папці». Рядок `arm64` таблиці «Перевірено запуском» не чіпано.

Перевірка Т14.13 (`grep -c … README.md`): `pigeon-club_pgdata` → 1; `COMPOSE_PROJECT_NAME` → 2; `core.autocrlf=true` → 1; `Властивості робочої папки` → 1.

Хеш коміту: `476f8b5` (`Fix V6-5: …`).

### В6-6. `docs/MISSING.md` (Т14.13)

Рядок про файли поза git додано в кінець розділу «Не робимо», рядок про Windows — у кінець розділу «Не перевірено: повторити на машині кандидата». Пункт про arm64 не чіпано.

Перевірка: `grep -c "якого немає в git" docs/MISSING.md` → 1; `grep -c Windows docs/MISSING.md` → 1.

Хеш коміту: `347133c` (`Fix V6-6: …`).

### Підсумкова перевірка після запуску 13

Виконано на коміті `347133c` (після нього лише цей розділ звіту). З обхідними шляхами середовища.

| Що | Команда | Фактичний вивід |
|---|---|---|
| усі тести і статичні перевірки | `./scripts/test.sh` | код 0; `All checks passed!`; `Success: no issues found in 40 source files`; `428 passed, 2 deselected in 50.18s` |
| чистий клон | `./scripts/check-clean-clone.sh` | код 0; усі нові кроки пройдено; `428 passed, 2 deselected in 49.47s`; `SIM CHECK PASS races=4`; `check-clean-clone: OK`; образів `pigeon-clean-clone-*` після прогону 0 |
| дані переживають `down` і `up` | `./scripts/check-persistence.sh` | `check-persistence: OK`, код 0 |
| симулятор | `./scripts/check-simulator.sh` | `SIM CYCLE n=1 events=45 accepted=0 duplicate=45 conflict=0 rejected=0`, `SIM CHECK PASS races=4`, код 0 |
| платформи, самоперевірка | `./scripts/check-platforms.sh --self-test` | код 0 |
| `up`, `down`, повторний `up`, `down` | `docker compose up -d --wait`, `down`, `up -d --wait`, `down` | усі коди 0; після кожного `up` `app` і `db` `(healthy)`, `simulator` `Up`; `GET /healthz` → `{"status":"ok"}` |

Після перевірки: `docker ps -a` порожній, том `pigeon-club_pgdata` на місці. Кількість тестів не змінилася: 428 (pytest-тестів у В6-1 … В6-6 немає, Т14.10 … Т14.13 — запуски й `grep`).

Том `pigeon-club_pgdata` не видаляли. Прогони `check-clean-clone.sh` працюють під назвою `pigeon-clean-clone` і видаляють лише власні том, мережу й образи.

### Що не перевірено в запуску 13

- Windows, Git Bash, WSL і Docker Desktop: умову CRLF відтворено на Linux параметром `core.autocrlf=true`, файли `._*` і `.DS_Store` створено командою `printf`, а не macOS (`docs/MISSING.md`).
- Збирання для `linux/arm64` і `docker compose up` на arm64: у середовищі немає емуляції.
- Чистий запуск без обхідних шляхів середовища (проксі, дзеркало образів): на машині кандидата.
- Рядок `arm64` таблиці «Перевірено запуском» у README і пункт про arm64 в `docs/MISSING.md` не змінювано за вказівкою оркестратора: їх уточнить він за журналом.
- Скрипт `check-platforms.sh` без `--self-test` у цьому запуску не запускався: його В6-1 … В6-6 не торкаються.
- Скіл ponytail прочитано за посиланням (WebFetch повернув стислий виклад правил); рівень `full`.

### Відступи від плану і специфікацій (запуск 13)

Немає. Рядки взято з плану дослівно; прогони після В6-1 … В6-4 збіглися з очікуваними станами плану (129 рядків `w/crlf`; `project name must not be empty`; чотири шляхи в `app`; код 0 і `428 passed`).

### Спрощення (запуск 13)

Нових немає. Відомі межі, що випливають із плану: перевірка `/srv` шукає лише `._*` і `.DS_Store`, а `Thumbs.db`, `desktop.ini` і `…:Zone.Identifier` потрапляють в образ і нічого не ламають (перевірено планувальником); сторонній файл `.py` поза git, що лежить у `pigeon/`, `simulator/` чи `tests/`, потрапляє в образ і його перевірятимуть `ruff` і `mypy` (замінити, якщо образ збиратиметься з вмісту git, а не з робочої папки; `docs/MISSING.md`). Два клони на одній машині ділять проєкт `pigeon-club` і том, поки не задано `COMPOSE_PROJECT_NAME` (README).

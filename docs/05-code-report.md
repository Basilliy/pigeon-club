STATUS: PARTIAL

Виконано крок 1 із 14. Наступний крок: крок 2 (ядро: справжній час заходу). Зупинено на межі кроку за правилом «кілька запусків».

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
| `README.md`, `docs/MISSING.md` | запуск і тести; перелік кроків 2 … 14 як незроблених (Р-13) |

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

## Підсумкова перевірка

Це запуск 1 із 14 кроків; повної підсумкової перевірки (`check-persistence.sh`, симулятор, повторний `up` після `down`) ще немає: їх вводять кроки 10 і 11. Зараз:

- `./scripts/test.sh` → код 0; ruff `All checks passed!`; mypy `Success: no issues found in 8 source files`; pytest `6 passed`.
- `docker compose up -d --wait` → код 0; `down` → код 0 (вивід вище).

Кількість тестів: 6 (Т1.1 … Т1.6).

## Що не перевірено і чому

- **arm64**: не перевірено, у середовищі лише amd64 (`docs/05-environment.md`). Колеса `psycopg-binary` і `ruff`/`mypy` для arm64 запуском не перевірено.
- **Чистий запуск без особливостей середовища**: усе зібрано і запущено з обхідними шляхами з `docs/05-environment.md`: базовий образ `python:3.14.11-slim-trixie` підмінено через `additional_contexts` на `local/python-proxy:3.14.11-slim-trixie` (з сертифікатом проксі), збирання з `network: host` і `HTTPS_PROXY`. Додатковий файл compose лежить поза репозиторієм і підключається змінною `COMPOSE_FILE`; у репозиторій нічого з цього не потрапило. `docker compose up` без цих обхідних шляхів перевіряє кандидат.
- Образи `postgres:18.7-trixie` і `python:3.14.11-slim-trixie` — локальні копії з дзеркала `mirror.gcr.io`; завантаження з Docker Hub не перевірено.
- Перевірка готовності `app` має `interval: 2s`, `retries: 30` за специфікацією; старт повільніший за 60 с на повільній машині не перевірявся.

## Відступи від плану і специфікацій

1. **Сигнатура `create_app`.** Специфікація (розділ 3, п. 8) каже `create_app(storage)`, архітектура (розділ 9.1) — `create_app(storage, static_dir)`. Документи суперечать, а `static_dir` потрібен лише з кроку 13 (сторінка). Зараз `create_app(storage)`; параметр додасть крок 13.
2. **Т1.1: червоний стан** — див. вище (404 замість відмови зʼєднання). Поведінки це не змінює.
3. **`.dockerignore`**: у специфікації його немає. Додано, щоб не передавати в контекст збирання `.git`, `docs`, `scratch`. Поведінки не змінює.
4. **`pigeon/schema.sql`** містить лише коментар: таблиці належать кроку 7 (план, крок 1, п. 6: «Сутність у базі. Не потрібна»), а механізм (`apply_schema` під `pg_advisory_xact_lock`, читання файлу, `schema_error`) уже є і перевірений вручну. Автотеста, що схема створюється, немає, бо створювати поки нічого.
5. **`simulator/`**: `Dockerfile` не копіює `simulator/` і `mypy` не перевіряє його, бо пакета ще немає (специфікація, розділ 5, показує кінцевий стан). Крок 11 додасть `COPY simulator/`, `simulator/ruff.toml` і `files` у `[tool.mypy]`. Так само сервіс `simulator` і змінну `APP_URL` у `tests` додадуть кроки 11 і 10.
6. **Коміт-хеш у звіті** записується окремим комітом після кроку (див. вище): без `--amend` інакше не можна.

## Спрощення

- `PostgresStorage.ping` ловить `psycopg.OperationalError` і `PoolTimeout`: цього досить для 503 за Р-9. Інші помилки бази (`psycopg.Error` поза `OperationalError`) дають 500 за загальним обробником. Межа: коли кроки 7, 8 додадуть запити, може знадобитися розширити перелік; умова заміни — тест на 503 для нового запиту.
- Лічильник очікування бази — прості спроби щосекунди до 60 с без експоненційної затримки. Межа: одна база в локальній мережі compose; замінити, якщо база стане віддаленою.
- Ключ `pg_advisory_xact_lock` — довільна константа `7243001`. Межа: одна база на один застосунок; замінити, якщо в тій самій базі зʼявиться інший застосунок з advisory-замками.
- Журнал: один рядок `рівень код ключ=значення` через `logging` без структурованого формату. Межа: достатньо для `docker compose logs`; замінити на JSON-журнал, якщо потрібен збір журналів.
- Обробник `Exception` пише в журнал стек (`log.error(..., exc_info=exc)`); код 500 і тіло `{"status":"error"}` перевірено запуском (контрольний прогін А: відповідь 500), а рядок журналу зі стеком окремо не дивився. За документацією Starlette `ServerErrorMiddleware` після відповіді піднімає виняток далі, тож стек, імовірно, потрапляє в журнал і від `uvicorn` (не перевірено). Тест на журнал план не вимагає (розділ «Не робимо»).
- `access_log=False` у uvicorn: перевірка готовності б'є в `/healthz` щодві секунди і засмічувала б журнал. Рядки про відхилення (Р-10) пише застосунок сам. Межа: немає журналу всіх запитів; увімкнути, якщо знадобиться діагностика.

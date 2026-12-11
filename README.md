# Клуб поштових голубів

Застосунок для клубу поштових голубів: приймає події електронних таймерів і рахує результати перегонів за протоколом із `docs/00-task.md`. Роботу над ним ще не завершено: що зроблено і чого бракує, видно в `docs/MISSING.md`.

## Запуск

```sh
docker compose up -d --wait
curl -fsS http://localhost:8080/healthz    # {"status":"ok"}
docker compose down
```

Події таймерів приймає `POST /events` (одна подія JSON у тілі, `Content-Type` не важливий):

```sh
curl -s -X POST http://localhost:8080/events \
  -d '{"type":"ring_replaced","old_ring":"A-1","new_ring":"A-2"}'    # {"status":"accepted"}
```

Повтор тієї самої події дає `{"status":"duplicate"}`. Подія з уже зайнятим ключем, але іншим вмістом дає `{"status":"conflict"}`: чинною лишається перша, а відхилену видно в `GET /api/v1/conflicts`. Тіло, яке не можна розібрати, дає 400 з кодом причини, база недоступна — 503.

Результати перегонів віддає `GET /races/{race_id}/results`: масив `{"ring", "speed_m_per_min"}` від найшвидшого, швидкість із двома знаками. Результат щоразу рахується з усіх подій, тож порядок надходження подій не важливий. Невідомі перегони дають 404 `{"error":"race_not_found"}`, перегони без результатів — `[]`:

```sh
curl -s http://localhost:8080/races/R1/results    # [{"ring":"UA-26-0001","speed_m_per_min":1379.31}]
```

Дані `db` лежать в іменованому томі `pgdata`: `docker compose down` їх зберігає, а `docker compose down -v` видаляє разом з томом.

Потрібні лише Docker і `docker compose`. Порт на машині змінює змінна `APP_PORT` (за замовчуванням 8080). Зараз працюють `db` (PostgreSQL), `app` (`/healthz`, `POST /events`, `GET /races/{race_id}/results`, `GET /api/v1/conflicts`) і `simulator`; решта зʼявиться в наступних кроках плану (`docs/02-plan.md`).

## Симулятор таймерів

Сервіс `simulator` стартує разом з іншими (`docker compose up -d --wait`) і шле застосунку сезон із чотирьох перегонів, усі ідентифікатори з префіксом `SIM-`. Події кожного циклу надходять у випадковому порядку, частина з повторами; після циклу він читає результати чотирьох перегонів і порівнює з очікуваними. У журналі видно результат:

```sh
docker compose logs simulator    # ... SIM CHECK PASS races=4
docker compose stop simulator    # зупиняє лише симулятор
./scripts/check-simulator.sh     # один цикл і перевірка; код 0 лише при SIM CHECK PASS
```

Файл сезону — `simulator/season.json`. Налаштування (змінні середовища): `SIM_TARGET_URL` (`http://app:8080`), `SIM_INTERVAL_MS` (100), `SIM_PAUSE_S` (30), `SIM_SEED` (1). Режими: `python -m simulator run|once|verify`. Якщо в базі лежать дані іншої версії сезону, симулятор друкує `SIM CONFLICT`; чиста база: `docker compose down -v`.

## Тести

```sh
./scripts/test.sh
```

Скрипт збирає образ `tests`, піднімає тестову базу `test-db` і запускає в контейнері `ruff`, `mypy` і `pytest`. Код виходу 0 лише тоді, коли зелені всі три. Тестова база окрема від `db` і не зберігає даних.

Перевірка, що дані переживають `down` і `up`:

```sh
./scripts/check-persistence.sh
```

Скрипт зупиняє стек (без `-v`), піднімає `db` і `app`, надсилає в `app` перегони `CHK-R1` і прихід, зупиняє стек, піднімає `db` і `app` знову і лише читає результат. Код 0, якщо результат на місці. Скрипт лишає `db` і `app` запущеними; дані з префіксом `CHK-` лишаються в томі.

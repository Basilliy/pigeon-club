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

Потрібні лише Docker і `docker compose`. Порт на машині змінює змінна `APP_PORT` (за замовчуванням 8080). Зараз працюють `db` (PostgreSQL) і `app` (`/healthz`, `POST /events`, `GET /races/{race_id}/results`, `GET /api/v1/conflicts`); решта сервісів зʼявиться в наступних кроках плану (`docs/02-plan.md`).

## Тести

```sh
./scripts/test.sh
```

Скрипт збирає образ `tests`, піднімає тестову базу `test-db` і запускає в контейнері `ruff`, `mypy` і `pytest`. Код виходу 0 лише тоді, коли зелені всі три. Тестова база окрема від `db` і не зберігає даних.

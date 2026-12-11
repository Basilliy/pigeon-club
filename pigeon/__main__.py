"""Process entry point: `python -m pigeon`."""

import logging
import os
import sys
import time

import psycopg
import uvicorn

from pigeon.storage import PostgresStorage, StorageUnavailable, apply_schema, open_pool
from pigeon.web import create_app

log = logging.getLogger("pigeon")

DB_WAIT_SECONDS = 60


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    url = os.environ.get("DATABASE_URL")
    if not url:
        log.error("config_error reason=DATABASE_URL_missing")
        return 1
    try:
        port = int(os.environ.get("PORT", "8080"))
    except ValueError:
        log.error("config_error reason=PORT_not_a_number")
        return 1

    deadline = time.monotonic() + DB_WAIT_SECONDS
    while True:
        try:
            conn = psycopg.connect(url, connect_timeout=5)
            break
        except psycopg.OperationalError as e:
            if time.monotonic() >= deadline:
                log.error("db_unreachable waited_s=%d error=%s", DB_WAIT_SECONDS, e)
                return 1
            time.sleep(1)
    try:
        with conn:
            apply_schema(conn)
    except psycopg.Error as e:
        log.error("schema_error error=%s", e)
        return 1
    finally:
        conn.close()

    try:
        pool = open_pool(url)
    except StorageUnavailable as e:
        log.error("db_unreachable error=%s", e.__cause__)
        return 1
    try:
        server = uvicorn.Server(
            uvicorn.Config(
                create_app(PostgresStorage(pool)),
                host="0.0.0.0",  # the container must be reachable from outside
                port=port,
                log_config=None,
                access_log=False,
            )
        )
        server.run()
    finally:
        pool.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

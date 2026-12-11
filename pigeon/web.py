import logging

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from pigeon import service
from pigeon.storage import LoopGuard, Storage, StorageUnavailable

log = logging.getLogger("pigeon")


def _json(body: str, status: int = 200, headers: dict[str, str] | None = None) -> Response:
    return Response(body, status_code=status, media_type="application/json", headers=headers)


def create_app(storage: Storage) -> Starlette:
    # Handlers are thin `async def`s: they read the request and hand all work to `service` in a
    # worker thread. The guard turns any storage call made on the event loop into a 500.
    guarded = LoopGuard(storage)

    async def healthz(request: Request) -> Response:
        r = await run_in_threadpool(service.health, guarded)
        return _json(r.body, r.status)

    async def post_events(request: Request) -> Response:
        body = await request.body()  # bytes, whatever the Content-Type says
        r = await run_in_threadpool(service.ingest_event, guarded, body)
        return _json(r.body, r.status)

    async def get_results(request: Request) -> Response:
        r = await run_in_threadpool(service.race_results, guarded, request.path_params["race_id"])
        return _json(r.body, r.status)

    async def api_conflicts(request: Request) -> Response:
        r = await run_in_threadpool(service.conflicts, guarded)
        return _json(r.body, r.status)

    async def not_found_or_wrong_method(request: Request, exc: Exception) -> Response:
        assert isinstance(exc, HTTPException)
        if exc.status_code == 405:
            return _json('{"error":"method_not_allowed"}', 405, dict(exc.headers or {}))
        return _json('{"error":"not_found"}', 404)

    async def unavailable(request: Request, exc: Exception) -> Response:
        log.warning("storage_unavailable status=503")
        return _json('{"status":"unavailable"}', 503)

    async def unexpected(request: Request, exc: Exception) -> Response:
        log.error("unexpected_error status=500", exc_info=exc)
        return _json('{"status":"error"}', 500)

    return Starlette(
        routes=[
            Route("/healthz", healthz, methods=["GET"]),
            Route("/events", post_events, methods=["POST"]),
            # `:path`, because a race_id is an opaque string and may contain "/" (plan R-5)
            Route("/races/{race_id:path}/results", get_results, methods=["GET"]),
            Route("/api/v1/conflicts", api_conflicts, methods=["GET"]),
        ],
        exception_handlers={
            404: not_found_or_wrong_method,
            405: not_found_or_wrong_method,
            StorageUnavailable: unavailable,
            Exception: unexpected,
        },
    )

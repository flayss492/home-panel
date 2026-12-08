"""Блокировка cross-site записей (как в HomeHub)."""

from __future__ import annotations

from urllib.parse import urlsplit

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

_WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def _is_cross_site_write(request: Request) -> bool:
    if request.method not in _WRITE_METHODS:
        return False
    fetch_site = request.headers.get("sec-fetch-site")
    if fetch_site:
        return fetch_site not in ("same-origin", "none")
    origin = request.headers.get("origin")
    if not origin:
        return False
    return urlsplit(origin).netloc != request.headers.get("host", "")


class BlockCrossSiteWritesMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            request = Request(scope, receive)
            if _is_cross_site_write(request):
                response = JSONResponse(
                    status_code=403,
                    content={"detail": "Запрос с другого сайта отклонён."},
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)
import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from .config import get_settings
from .problem import problem

logger = structlog.get_logger()
REQUEST_ID_HEADER = "X-Request-Id"


def client_ip(request: Request) -> str:
    """Значение, которое выставил наш nginx (X-Real-IP), иначе адрес сокета."""
    forwarded = request.headers.get("x-real-ip")
    if forwarded:
        return forwarded.strip()
    return request.client.host if request.client else "unknown"


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex
        started = time.perf_counter()
        with structlog.contextvars.bound_contextvars(request_id=request_id):
            try:
                response = await call_next(request)
            except Exception:
                logger.exception("request_failed", method=request.method, path=request.url.path)
                response = problem(request, 500, "Внутренняя ошибка", "Мы уже разбираемся")
            response.headers[REQUEST_ID_HEADER] = request_id
            logger.info(
                "request",
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
            )
            return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "DENY")
        return response


class BodyLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        limit = get_settings().body_limit_bytes
        raw = request.headers.get("content-length")
        if raw and raw.isdigit() and int(raw) > limit:
            return JSONResponse(
                {
                    "type": "about:blank",
                    "title": "Слишком большое тело запроса",
                    "status": 413,
                    "instance": request.url.path,
                },
                status_code=413,
                media_type="application/problem+json",
            )
        return await call_next(request)

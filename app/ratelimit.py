from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from starlette.requests import Request
from starlette.responses import JSONResponse

from .problem import problem


def key_func(request: Request) -> str:
    forwarded = request.headers.get("x-real-ip")
    if forwarded:
        return forwarded.strip()
    return request.client.host if request.client else "unknown"


limiter = Limiter(key_func=key_func, headers_enabled=False)


async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    response = problem(
        request,
        429,
        "Слишком много попыток",
        "Подождите немного и попробуйте снова",
    )
    try:
        response.headers["Retry-After"] = str(exc.detail.split(" ")[0]) if exc.detail else "60"
    except Exception:
        pass
    return response

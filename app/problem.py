from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_MEDIA_TYPE = "application/problem+json"


def problem(
    request: Request,
    status: int,
    title: str,
    detail: str | None = None,
    errors: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": title,
        "status": status,
        "instance": request.url.path,
    }
    if detail:
        body["detail"] = detail
    if errors:
        body["errors"] = errors
    return JSONResponse(body, status_code=status, media_type=PROBLEM_MEDIA_TYPE)


def field_errors(exc: RequestValidationError) -> list[dict[str, Any]]:
    result = []
    for error in exc.errors():
        location = [str(item) for item in error.get("loc", []) if item != "body"]
        result.append(
            {
                "field": ".".join(location) or "body",
                "message": error.get("msg", "некорректное значение"),
            }
        )
    return result


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) else None
    return problem(request, exc.status_code, "Ошибка запроса", detail)


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return problem(
        request,
        422,
        "Некорректные данные",
        "Проверьте поля формы",
        errors=field_errors(exc),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return problem(request, 500, "Внутренняя ошибка", "Мы уже разбираемся")

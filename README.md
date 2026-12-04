# api — BackSpace public API

Принимает заявки кандидатов, кладёт их в Postgres и outbox-очередь (см. `infra/docs/adr/0004-outbox-postgres.md`).

## Локально

```bash
uv sync
export DATABASE_URL="sqlite:///./local.db"   # без Postgres тоже работает
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

Тесты: `uv run pytest` (SQLite по умолчанию, без docker).

## Контракт

`GET /openapi.json` — источник правды. Snapshots: `openapi.json` в корне (генерируется `uv run python scripts/dump_openapi.py`).

Эндпоинты: `GET /healthz`, `GET /readyz`, `POST /api/applications` (201), ошибки — `application/problem+json`.

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | `postgresql+psycopg://user:pass@host:5432/db` |
| `TURNSTILE_SECRET_KEY` | пусто = проверка Turnstile выключена (только dev) |
| `ALLOWED_ORIGINS` | CORS, через запятую |
| `ALLOW_DRY_RUN` | `1` разрешает заголовок `X-Dry-Run: 1` на staging |
| `RATE_LIMIT_HOUR` / `RATE_LIMIT_DAY` | лимиты slowapi, по умолчанию `5/hour`, `20/day` |
| `HASH_SALT` | соль для псевдонимизации IP/UA в заявке |

## Ветки и PR

`main` защищён (см. `infra/docs/adr/0006-cicd.md`): PR + 1 approve + зелёный CI. Ветки `feat/<issue>-<slug>`.

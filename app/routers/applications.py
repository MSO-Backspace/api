import hashlib
from datetime import date
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..middleware import client_ip
from ..models import Application, Outbox
from ..problem import problem
from ..ratelimit import limiter
from ..schemas import ApplicationIn, ApplicationOut
from ..turnstile import verify_token

logger = structlog.get_logger()
settings = get_settings()

router = APIRouter(prefix="/api/applications", tags=["applications"])


def _hash(value: str | None) -> str | None:
    if not value:
        return None
    return hashlib.sha256((settings.hash_salt + value).encode()).hexdigest()


@router.post(
    "",
    response_model=ApplicationOut,
    status_code=201,
    responses={409: {"description": "Заявка уже отправлена сегодня"}, 429: {}},
)
@limiter.limit(settings.rate_limit_day)
@limiter.limit(settings.rate_limit_hour)
async def create_application(
    request: Request,
    payload: ApplicationIn,
    db: Annotated[Session, Depends(get_db)],
):
    ip = client_ip(request)

    if not await verify_token(payload.turnstile_token, ip):
        logger.info("turnstile_rejected", ip_hash=_hash(ip))
        return problem(request, 400, "Проверка не пройдена", "Обновите страницу и попробуйте снова")

    dry_run = settings.allow_dry_run and request.headers.get("x-dry-run") == "1"
    email_lower = str(payload.email).lower()
    today = date.today()

    exists = db.scalar(
        select(Application.id).where(
            Application.email_lower == email_lower,
            Application.created_date == today,
        )
    )
    if exists:
        return problem(
            request,
            409,
            "Заявка уже отправлена",
            "Мы получили заявку с этой почтой сегодня. Если нужно что-то изменить — напишите нам",
        )

    application = Application(
        id=__import__("uuid").uuid4().hex,
        full_name=payload.full_name,
        email=str(payload.email),
        email_lower=email_lower,
        phone=payload.phone,
        telegram=payload.telegram,
        faculty=payload.faculty,
        course=payload.course,
        direction=payload.direction,
        motivation=payload.motivation,
        consent=payload.consent,
        source=payload.source,
        is_dry_run=dry_run,
        ip_hash=_hash(ip),
        ua_hash=_hash(request.headers.get("user-agent")),
    )
    db.add(application)
    if not dry_run:
        event = {
            "application_id": application.id,
            "full_name": application.full_name,
            "email": application.email,
            "phone": application.phone,
            "telegram": application.telegram,
            "faculty": application.faculty,
            "course": application.course,
            "direction": application.direction,
            "motivation": application.motivation,
            "source": application.source,
        }
        db.add(Outbox(topic="application_created", payload=event))

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return problem(request, 409, "Заявка уже отправлена", "Попробуйте завтра или напишите нам")

    logger.info("application_created", application_id=application.id, dry_run=dry_run)
    return ApplicationOut(id=application.id)

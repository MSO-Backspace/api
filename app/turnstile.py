import httpx
import structlog

from .config import get_settings

logger = structlog.get_logger()
VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


async def verify_token(token: str, ip: str | None) -> bool:
    settings = get_settings()
    if not settings.turnstile_secret:
        logger.warning("turnstile_disabled")
        return True
    if not token:
        return False
    data = {"secret": settings.turnstile_secret, "response": token}
    if ip:
        data["remoteip"] = ip
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(VERIFY_URL, data=data)
        return bool(response.json().get("success"))
    except (httpx.HTTPError, ValueError):
        logger.exception("turnstile_unreachable")
        return False

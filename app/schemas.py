import re
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

Direction = Literal["web", "api", "notify", "design", "media", "other"]


def _digits(value: str) -> str:
    return re.sub(r"[^\d+]", "", value)


class ApplicationIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    telegram: str | None = Field(default=None, max_length=64)
    faculty: str | None = Field(default=None, max_length=120)
    course: Literal[1, 2, 3, 4, 5, 6]
    direction: Direction
    motivation: str = Field(min_length=50, max_length=2000)
    consent: bool
    turnstile_token: str = ""
    honeypot: str = ""
    source: str | None = Field(default=None, max_length=64)

    @field_validator("full_name", "faculty")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = _digits(value.strip())
        if len(cleaned.replace("+", "")) < 10:
            raise ValueError("телефон должен содержать не меньше 10 цифр")
        return cleaned

    @field_validator("telegram")
    @classmethod
    def check_telegram(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        handle = value.strip().lstrip("@")
        if not re.fullmatch(r"[A-Za-z0-9_]{4,32}", handle):
            raise ValueError("телеграм — 4–32 символа: латиница, цифры, _")
        return "@" + handle

    @model_validator(mode="after")
    def business_rules(self) -> "ApplicationIn":
        if self.honeypot:
            raise ValueError("заявка отклонена")
        if not self.consent:
            raise ValueError("нужно согласие на обработку персональных данных")
        return self


class ApplicationOut(BaseModel):
    id: str

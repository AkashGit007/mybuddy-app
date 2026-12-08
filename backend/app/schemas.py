import re
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


def normalise_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 320 or not _EMAIL_RE.match(value):
        raise ValueError("Enter a valid email address")
    return value


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)
    workspace_name: Name | None = None

    _check_email = field_validator("email")(normalise_email)


class LoginRequest(BaseModel):
    email: str
    password: str = Field(max_length=128)

    _check_email = field_validator("email")(normalise_email)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str


class WorkspaceCreate(BaseModel):
    name: Name


class WorkspaceOut(BaseModel):
    id: uuid.UUID
    name: str
    role: str


class BrandCreate(BaseModel):
    name: Name
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)] = (
        "fashion"
    )


class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    category: str
    created_at: datetime


ProductCategory = Literal[
    "tops", "bottoms", "dresses", "outerwear", "activewear", "ethnic_wear", "accessories", "footwear"
]
Gender = Literal["women", "men", "unisex", "kids"]
PriceTier = Literal["budget", "mid_range", "premium", "luxury"]
Currency = Literal["INR", "USD", "EUR", "GBP"]
LaunchTarget = Literal["within_3_months", "3_to_6_months", "6_to_12_months", "over_12_months"]


class BriefIn(BaseModel):
    product_category: ProductCategory
    audience_gender: Gender
    audience_age_min: int = Field(ge=0, le=100)
    audience_age_max: int = Field(ge=0, le=100)
    audience_region: Name
    price_tier: PriceTier
    budget_amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    budget_currency: Currency
    launch_target: LaunchTarget
    style_keywords: list[str] = Field(default_factory=list, max_length=10)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("style_keywords")
    @classmethod
    def clean_keywords(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            keyword = value.strip().lower()
            if not keyword:
                continue
            if len(keyword) > 40:
                raise ValueError("Each style keyword must be 40 characters or fewer")
            if keyword not in cleaned:
                cleaned.append(keyword)
        return cleaned

    @model_validator(mode="after")
    def check_age_order(self) -> "BriefIn":
        if self.audience_age_min > self.audience_age_max:
            raise ValueError("Minimum age cannot be higher than maximum age")
        return self


class BriefOut(BaseModel):
    id: uuid.UUID
    brand_id: uuid.UUID
    product_category: str
    audience_gender: str
    audience_age_min: int
    audience_age_max: int
    audience_region: str
    price_tier: str
    budget_amount: Decimal
    budget_currency: str
    launch_target: str
    style_keywords: list[str]
    notes: str | None
    updated_at: datetime

import re
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Literal, Optional, List


# ── Auth ──────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: Literal["stylist"] = "stylist"
    slug: str
    location: Optional[str] = None

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain a lowercase letter")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain an uppercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain a number")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    name: str
    role: str
    slug: Optional[str] = None


# ── Services ──────────────────────────────────────────────────────────────────

class ServiceCreate(BaseModel):
    name: str
    base_price: float = Field(ge=0)
    base_time_hours: float = Field(gt=0)
    description: Optional[str] = None


class ServiceUpdate(BaseModel):
    name: Optional[str] = None
    base_price: Optional[float] = Field(default=None, ge=0)
    base_time_hours: Optional[float] = Field(default=None, gt=0)
    description: Optional[str] = None


class ServiceOut(BaseModel):
    id: str
    name: str
    base_price: float
    base_time_hours: float
    description: Optional[str] = None

    model_config = {"from_attributes": True}


# ── Stylist public profile ────────────────────────────────────────────────────

class StylistPublicProfile(BaseModel):
    name: str
    slug: str
    bio: Optional[str] = None
    location: Optional[str] = None
    services: List[ServiceOut]


# ── Intake ────────────────────────────────────────────────────────────────────

class StartIntakeRequest(BaseModel):
    client_name: str
    client_email: EmailStr
    service_id: str
    appointment_at: Optional[datetime] = None


class StartIntakeResponse(BaseModel):
    token: str
    service: ServiceOut
    stylist_name: str


class ChangeServiceRequest(BaseModel):
    service_id: str


class HairProfileSubmit(BaseModel):
    # Hair details
    length: Literal["twa", "ear", "chin", "shoulder", "armpit", "mid_back", "waist_plus"]
    density: Literal["low", "medium", "high"]
    porosity: Literal["low", "medium", "high", "unsure"]
    thickness: Literal["fine", "medium", "coarse"]
    condition: Literal["healthy", "dry", "damaged", "transitioning"]
    # Hair history
    last_relaxer: Literal["never", "lt_6mo", "6_12mo", "gt_1yr"]
    last_color: Literal["never", "lt_3mo", "3_6mo", "gt_6mo"]
    last_heat: Literal["this_week", "this_month", "this_year", "rarely"]
    has_breakage: bool
    # Preparation
    is_washed: bool
    is_detangled: bool
    is_product_free: bool
    # Goals
    style_inspiration: Optional[str] = Field(default=None, max_length=2000)
    preferred_duration_hours: Optional[float] = Field(default=None, gt=0)
    scalp_issues: Optional[str] = Field(default=None, max_length=2000)


class EstimateOut(BaseModel):
    estimated_service_hours: float
    prep_time_minutes: int
    suggested_price_min: float
    suggested_price_max: float
    complexity_score: float


class IntakeSubmitResponse(BaseModel):
    message: str
    client_name: str
    service_name: str
    stylist_name: str
    estimate: EstimateOut


# ── Decision ──────────────────────────────────────────────────────────────────

class DecisionRequest(BaseModel):
    status: Literal["pending", "reviewed", "confirmed", "rescheduled", "prep_requested"]
    stylist_note: Optional[str] = None
    adjusted_price_min: Optional[float] = Field(default=None, ge=0)
    adjusted_price_max: Optional[float] = Field(default=None, ge=0)


# ── Profile management ────────────────────────────────────────────────────────

class ProfileUpdate(BaseModel):
    bio: Optional[str] = None
    location: Optional[str] = None
    instagram: Optional[str] = None

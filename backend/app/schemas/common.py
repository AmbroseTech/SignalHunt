from typing import Any, Optional

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=120)
    referral_code: Optional[str] = Field(default=None, max_length=32)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=120)
    username: Optional[str] = Field(default=None, max_length=64)
    bio: Optional[str] = Field(default=None, max_length=1000)
    company: Optional[str] = Field(default=None, max_length=120)
    website: Optional[str] = Field(default=None, max_length=255)
    is_public: Optional[bool] = None


class SourceCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)
    source_type: str = Field(pattern="^(github|rss|website|user_url)$")
    config: dict[str, Any] = Field(default_factory=dict)
    collection_interval_minutes: int = Field(default=360, ge=15, le=10080)
    rate_limit_per_minute: int = Field(default=20, ge=1, le=300)


class SubmitURLRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)


class AnalyzeRequest(BaseModel):
    weights: Optional[dict[str, float]] = None


class MergeProblemRequest(BaseModel):
    target_problem_id: str


class CompetitorCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    website: Optional[str] = Field(default=None, max_length=500)
    positioning: str = Field(default="Not yet verified from public sources", max_length=1000)
    target_customers: str = Field(default="Unavailable", max_length=255)
    public_pricing: str = Field(default="Unavailable (unverified)", max_length=255)
    advertised_features: list[str] = Field(default_factory=list)
    problem_id: Optional[str] = None
    complaint_summary: str = Field(default="", max_length=1000)
    missing_capabilities: list[str] = Field(default_factory=list)


class WatchlistCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    followed_industries: list[str] = Field(default_factory=list)
    followed_keywords: list[str] = Field(default_factory=list)


class WatchlistUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1000)
    followed_industries: Optional[list[str]] = None
    followed_keywords: Optional[list[str]] = None


class WatchlistItemAddRequest(BaseModel):
    problem_id: str
    notes: str = Field(default="", max_length=1000)


class SaveOpportunityRequest(BaseModel):
    problem_id: str
    notes: str = Field(default="", max_length=1000)


class ValidationProjectCreateRequest(BaseModel):
    problem_id: str
    title: Optional[str] = Field(default=None, max_length=200)


class ValidationProjectUpdateRequest(BaseModel):
    status: Optional[str] = Field(default=None, pattern="^(planning|interviewing|testing|validated|invalidated)$")
    signups_count: Optional[int] = Field(default=None, ge=0)
    waitlist_count: Optional[int] = Field(default=None, ge=0)
    preorders_count: Optional[int] = Field(default=None, ge=0)


class ValidationInterviewCreateRequest(BaseModel):
    interviewee_role: str = Field(min_length=1, max_length=150)
    outcome: str = Field(default="neutral", pattern="^(positive|negative|neutral)$")
    willing_to_pay: Optional[str] = Field(default=None, max_length=100)
    notes: str = Field(default="", max_length=2000)


class ValidationResponseCreateRequest(BaseModel):
    channel: str = Field(default="survey", max_length=64)
    sentiment: str = Field(default="neutral", pattern="^(positive|negative|neutral)$")
    feedback: str = Field(min_length=1, max_length=2000)
    converted_to_signup: bool = False


class PublicReportCreateRequest(BaseModel):
    problem_id: str
    title: Optional[str] = Field(default=None, max_length=250)
    summary: Optional[str] = Field(default=None, max_length=2000)
    is_public: bool = True
    collection_slug: Optional[str] = Field(default=None, max_length=120)


class PublicReportUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=250)
    summary: Optional[str] = Field(default=None, max_length=2000)
    is_public: Optional[bool] = None
    collection_slug: Optional[str] = Field(default=None, max_length=120)


class ChangePlanRequest(BaseModel):
    plan_slug: str = Field(min_length=1, max_length=50)

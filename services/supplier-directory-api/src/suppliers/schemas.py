"""
Pydantic schemas for the Supplier Directory.

Defines request/response models and validation for supplier records.
"""

from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field, field_validator, model_validator


# ── Constants ───────────────────────────────────────────────

VALID_CATEGORIES = frozenset({
    "medical_supplies",
    "laboratory_services",
    "pharmaceutical",
    "clinical_software",
    "it_infrastructure",
    "hr_and_payroll_software",
    "cleaning_and_facilities",
    "patient_communication",
    "billing_and_coding_software",
    "training_platforms",
})

VALID_STATUSES = frozenset({"active", "suspended"})

VALID_COUNTRIES = frozenset({"USA", "UK"})

COUNTRY_CURRENCY_MAP: dict[str, str] = {
    "USA": "USD",
    "UK": "GBP",
}

# ── Enums for API docs ──────────────────────────────────────


class SupplierStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


# ── Schemas ─────────────────────────────────────────────────


class SupplierBase(BaseModel):
    """Fields common to create, update, and response."""

    name: str = Field(..., min_length=1, description="Supplier trade name")
    country: str = Field(..., description="Contract country: USA or UK")
    categories: list[str] = Field(
        ..., min_length=1, description="List of service/product categories"
    )
    monthly_rate: float = Field(
        ..., gt=0, description="Current monthly cost in contract currency"
    )
    currency: str = Field(..., description="USD for USA, GBP for UK")
    status: str = Field(default="active", description="active or suspended")
    compliance_agreement: str | None = Field(
        default=None, description="BAA, DPA, both, or null"
    )
    contract_renewal_date: str | None = Field(
        default=None, description="Renewal date YYYY-MM-DD"
    )
    contact_email: str | None = Field(default=None, description="Account manager email")
    notes: str | None = Field(default=None, description="Internal notes")

    # ── Field-level validators ──────────────────────────────

    @field_validator("country")
    @classmethod
    def _validate_country(cls, v: str) -> str:
        if v not in VALID_COUNTRIES:
            raise ValueError(f"Country must be one of: {', '.join(sorted(VALID_COUNTRIES))}")
        return v

    @field_validator("categories")
    @classmethod
    def _validate_categories(cls, v: list[str]) -> list[str]:
        invalid = set(v) - VALID_CATEGORIES
        if invalid:
            raise ValueError(
                f"Invalid categories: {', '.join(sorted(invalid))}. "
                f"Valid: {', '.join(sorted(VALID_CATEGORIES))}"
            )
        return v

    @field_validator("status")
    @classmethod
    def _validate_status(cls, v: str) -> str:
        if v not in VALID_STATUSES:
            raise ValueError(f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}")
        return v

    @field_validator("compliance_agreement")
    @classmethod
    def _validate_compliance(cls, v: str | None) -> str | None:
        if v is not None and v not in ("BAA", "DPA", "both"):
            raise ValueError("compliance_agreement must be BAA, DPA, both, or null")
        return v

    @field_validator("contract_renewal_date")
    @classmethod
    def _validate_renewal_date(cls, v: str | None) -> str | None:
        if v is not None:
            try:
                date.fromisoformat(v)
            except ValueError as exc:
                raise ValueError(
                    "contract_renewal_date must be a valid date in YYYY-MM-DD format"
                ) from exc
        return v

    # ── Model-level validators ──────────────────────────────

    @model_validator(mode="after")
    def _validate_country_currency(self) -> "SupplierBase":
        """Currency must match the country."""
        expected = COUNTRY_CURRENCY_MAP.get(self.country)
        if expected and self.currency != expected:
            raise ValueError(
                f"Currency must be '{expected}' for country '{self.country}', "
                f"got '{self.currency}'."
            )
        return self


class SupplierCreate(SupplierBase):
    """Schema for creating a new supplier."""


class SupplierUpdate(BaseModel):
    """Schema for updating a supplier (all fields optional)."""

    name: str | None = Field(default=None, min_length=1)
    country: str | None = None
    categories: list[str] | None = None
    monthly_rate: float | None = Field(default=None, gt=0)
    currency: str | None = None
    status: str | None = None
    compliance_agreement: str | None = None
    contract_renewal_date: str | None = None
    contact_email: str | None = None
    notes: str | None = None

    @field_validator("name")
    @classmethod
    def _validate_update_name(cls, v: str | None) -> str | None:
        if v is not None and not v.strip():
            raise ValueError("Name must not be blank")
        return v

    @field_validator("country")
    @classmethod
    def _validate_country(cls, v: str | None) -> str | None:
        if v is not None and v not in VALID_COUNTRIES:
            raise ValueError(f"Country must be one of: {', '.join(sorted(VALID_COUNTRIES))}")
        return v

    @field_validator("categories")
    @classmethod
    def _validate_categories(cls, v: list[str] | None) -> list[str] | None:
        if v is not None:
            if not v:
                raise ValueError("At least one category is required")
            invalid = set(v) - VALID_CATEGORIES
            if invalid:
                raise ValueError(
                    f"Invalid categories: {', '.join(sorted(invalid))}. "
                    f"Valid: {', '.join(sorted(VALID_CATEGORIES))}"
                )
        return v

    @field_validator("status")
    @classmethod
    def _validate_status(cls, v: str | None) -> str | None:
        if v is not None and v not in VALID_STATUSES:
            raise ValueError(f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}")
        return v

    @field_validator("compliance_agreement")
    @classmethod
    def _validate_compliance(cls, v: str | None) -> str | None:
        if v is not None and v not in ("BAA", "DPA", "both"):
            raise ValueError("compliance_agreement must be BAA, DPA, both, or null")
        return v

    @field_validator("contract_renewal_date")
    @classmethod
    def _validate_renewal_date(cls, v: str | None) -> str | None:
        if v is not None:
            try:
                date.fromisoformat(v)
            except ValueError as exc:
                raise ValueError(
                    "contract_renewal_date must be a valid date in YYYY-MM-DD format"
                ) from exc
        return v

    @model_validator(mode="after")
    def _validate_country_currency(self) -> "SupplierUpdate":
        """If both country and currency are provided, they must be consistent."""
        if self.country and self.currency:
            expected = COUNTRY_CURRENCY_MAP.get(self.country)
            if expected and self.currency != expected:
                raise ValueError(
                    f"Currency must be '{expected}' for country '{self.country}', "
                    f"got '{self.currency}'."
                )
        return self


class SupplierResponse(SupplierBase):
    """Response schema for a supplier record."""

    id: int
    updated_at: str | None = None
    created_at: str | None = None

    model_config = {"from_attributes": True}


class SupplierListResponse(BaseModel):
    """Wrapper for list responses."""

    suppliers: list[SupplierResponse]
    count: int
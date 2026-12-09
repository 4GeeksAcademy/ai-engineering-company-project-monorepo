from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SupplierCountry(str, Enum):
    COLOMBIA = "Colombia"
    USA = "USA"


class SupplierCurrency(str, Enum):
    COP = "COP"
    USD = "USD"


class SupplierCategory(str, Enum):
    CARNE = "carne"
    VERDURAS_Y_HORTALIZAS = "verduras_y_hortalizas"
    SALSAS_Y_CONDIMENTOS = "salsas_y_condimentos"
    BEBIDAS = "bebidas"
    PACKAGING = "packaging"
    PRODUCTOS_LIMPIEZA = "productos_limpieza"
    LACTEOS = "lacteos"
    CARBON_Y_COMBUSTIBLE = "carbon_y_combustible"


class SupplierStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


class SupplierCreate(BaseModel):
    """Supplier fields supplied when creating a directory entry."""

    model_config = ConfigDict(use_enum_values=True)

    name: str
    country: SupplierCountry
    categories: list[SupplierCategory] = Field(min_length=1)
    rate_per_unit: float = Field(gt=0)
    currency: SupplierCurrency
    status: SupplierStatus
    contact_email: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_currency_matches_country(self) -> "SupplierCreate":
        expected_currency = {
            SupplierCountry.COLOMBIA.value: SupplierCurrency.COP.value,
            SupplierCountry.USA.value: SupplierCurrency.USD.value,
        }[self.country]
        if self.currency != expected_currency:
            raise ValueError(
                f"{self.country} suppliers must use {expected_currency}"
            )
        return self


class Supplier(SupplierCreate):
    """Complete stored supplier record, including its audit timestamp."""

    updated_at: datetime


class SupplierResponse(Supplier):
    """Supplier fields returned by the API, including its generated ID."""

    id: int


class SupplierRateUpdate(BaseModel):
    """A new positive supplier rate."""

    rate_per_unit: float = Field(gt=0)


class SupplierStatusUpdate(BaseModel):
    """A valid supplier status change."""

    status: SupplierStatus

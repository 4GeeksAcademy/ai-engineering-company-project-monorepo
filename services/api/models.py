from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


class Country(StrEnum):
    USA = "USA"
    SPAIN = "Spain"


class Currency(StrEnum):
    USD = "USD"
    EUR = "EUR"


class Category(StrEnum):
    LAST_MILE = "carrier_last_mile"
    INTERNATIONAL = "carrier_international"
    WAREHOUSE = "warehouse_supplies"
    PACKAGING = "packaging_materials"
    RETURNS = "reverse_logistics"
    FLEET = "fleet_maintenance"
    SOFTWARE = "it_and_wms_software"
    FACILITIES = "cleaning_and_facilities"


class Status(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


CURRENCY_BY_COUNTRY = {Country.USA: Currency.USD, Country.SPAIN: Currency.EUR}
Rate = Annotated[float, Field(strict=True, gt=0, allow_inf_nan=False)]


class SupplierRateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rate_per_shipment: Rate


class SupplierStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Status


class SupplierCreate(SupplierRateUpdate, SupplierStatusUpdate):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    country: Country
    categories: Annotated[list[Category], Field(min_length=1)]
    currency: Currency
    service_zone: str | None = None
    contact_email: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_contract_currency(self):
        if self.currency != CURRENCY_BY_COUNTRY[self.country]:
            raise ValueError(f"{self.country} suppliers must use {CURRENCY_BY_COUNTRY[self.country]}.")
        return self


class Supplier(SupplierCreate):
    id: int
    updated_at: datetime

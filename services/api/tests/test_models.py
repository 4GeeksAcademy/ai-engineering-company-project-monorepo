from datetime import datetime

import pytest
from pydantic import ValidationError

from models import (
    SupplierCategory,
    SupplierCountry,
    SupplierCreate,
    SupplierCurrency,
    SupplierRateUpdate,
    SupplierResponse,
    SupplierStatus,
    SupplierStatusUpdate,
)


VALID_SUPPLIER = {
    "name": "Carnes del Valle S.A.S.",
    "country": "Colombia",
    "categories": ["carne"],
    "rate_per_unit": 28500.0,
    "currency": "COP",
    "status": "active",
}


def test_valid_supplier_accepts_optional_fields_and_multiple_categories():
    supplier = SupplierCreate.model_validate(
        {
            **VALID_SUPPLIER,
            "categories": ["carne", "bebidas"],
            "contact_email": "ventas@example.com",
            "notes": "Preferred supplier",
        }
    )

    assert supplier.country == "Colombia"
    assert supplier.currency == "COP"
    assert supplier.categories == ["carne", "bebidas"]
    assert supplier.contact_email == "ventas@example.com"
    assert supplier.notes == "Preferred supplier"


def test_valid_enum_values_match_briefing():
    assert {item.value for item in SupplierCountry} == {"Colombia", "USA"}
    assert {item.value for item in SupplierCurrency} == {"COP", "USD"}
    assert {item.value for item in SupplierCategory} == {
        "carne",
        "verduras_y_hortalizas",
        "salsas_y_condimentos",
        "bebidas",
        "packaging",
        "productos_limpieza",
        "lacteos",
        "carbon_y_combustible",
    }
    assert {item.value for item in SupplierStatus} == {"active", "suspended"}


def test_required_supplier_fields_are_required():
    with pytest.raises(ValidationError):
        SupplierCreate()

    for field in ("name", "country", "categories", "rate_per_unit", "currency", "status"):
        supplier_data = {key: value for key, value in VALID_SUPPLIER.items() if key != field}
        with pytest.raises(ValidationError):
            SupplierCreate.model_validate(supplier_data)


def test_invalid_country_is_rejected():
    with pytest.raises(ValidationError):
        SupplierCreate.model_validate({**VALID_SUPPLIER, "country": "Canada"})


def test_currency_must_match_country():
    with pytest.raises(ValidationError, match="must use"):
        SupplierCreate.model_validate({**VALID_SUPPLIER, "currency": "USD"})

    with pytest.raises(ValidationError, match="must use"):
        SupplierCreate.model_validate(
            {
                **VALID_SUPPLIER,
                "country": "USA",
                "currency": "COP",
            }
        )


def test_empty_categories_are_rejected():
    with pytest.raises(ValidationError):
        SupplierCreate.model_validate({**VALID_SUPPLIER, "categories": []})


def test_invalid_category_is_rejected():
    with pytest.raises(ValidationError):
        SupplierCreate.model_validate(
            {**VALID_SUPPLIER, "categories": ["unlisted_category"]}
        )


def test_invalid_status_is_rejected():
    with pytest.raises(ValidationError):
        SupplierCreate.model_validate({**VALID_SUPPLIER, "status": "inactive"})

    with pytest.raises(ValidationError):
        SupplierStatusUpdate.model_validate({"status": "inactive"})


def test_zero_and_negative_rates_are_rejected():
    for rate in (0, -1, -0.01):
        with pytest.raises(ValidationError):
            SupplierCreate.model_validate({**VALID_SUPPLIER, "rate_per_unit": rate})
        with pytest.raises(ValidationError):
            SupplierRateUpdate.model_validate({"rate_per_unit": rate})


def test_response_includes_backend_generated_fields():
    response = SupplierResponse.model_validate(
        {
            **VALID_SUPPLIER,
            "id": 1,
            "updated_at": "2026-12-09T12:00:00",
        }
    )

    assert response.id == 1
    assert isinstance(response.updated_at, datetime)

"""TinyDB storage helpers for supplier records."""

from contextlib import contextmanager
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Iterator, Mapping

from tinydb import Query, TinyDB
from tinydb.storages import JSONStorage


# database.py is in services/api, so parents[2] is the repository root.
DEFAULT_DATABASE_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "suppliers.json"
)
SUPPLIERS_TABLE = "suppliers"
DELETED_SEED_SUPPLIERS_TABLE = "deleted_seed_suppliers"


def _json_default(value: Any) -> Any:
    """Convert common Python values that JSON does not support directly."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _to_json_values(value: Any) -> Any:
    """Convert nested model, enum, and datetime values to JSON-safe values."""
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="python")
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return _to_json_values(value.value)
    if isinstance(value, Mapping):
        return {key: _to_json_values(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_json_values(item) for item in value]
    return value


@contextmanager
def _open_suppliers_table(db_path: str | Path | None = None) -> Iterator[Any]:
    """Open the suppliers table and always close its database connection."""
    path = Path(db_path) if db_path is not None else DEFAULT_DATABASE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    database = TinyDB(path, storage=JSONStorage, default=_json_default)
    try:
        yield database.table(SUPPLIERS_TABLE)
    finally:
        database.close()


@contextmanager
def _open_deleted_seed_suppliers_table(
    db_path: str | Path | None = None,
) -> Iterator[Any]:
    """Open the table that remembers intentionally deleted seed suppliers."""
    path = Path(db_path) if db_path is not None else DEFAULT_DATABASE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    database = TinyDB(path, storage=JSONStorage, default=_json_default)
    try:
        yield database.table(DELETED_SEED_SUPPLIERS_TABLE)
    finally:
        database.close()


def _with_id(document: Any) -> dict[str, Any]:
    """Return a TinyDB document as a dictionary with its generated ID."""
    supplier = dict(document)
    supplier["id"] = document.doc_id
    return supplier


def insert_supplier(
    supplier: Mapping[str, Any] | Any,
    db_path: str | Path | None = None,
) -> int:
    """Insert a supplier and return its TinyDB-generated document ID."""
    supplier_data = _to_json_values(supplier)
    with _open_suppliers_table(db_path) as table:
        return table.insert(supplier_data)


def get_all_suppliers(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Return every supplier, including its TinyDB-generated ID."""
    with _open_suppliers_table(db_path) as table:
        return [_with_id(document) for document in table]


def get_supplier_by_id(
    supplier_id: int,
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Return one supplier by ID, or None when it does not exist."""
    with _open_suppliers_table(db_path) as table:
        document = table.get(doc_id=supplier_id)
        return _with_id(document) if document is not None else None


def update_supplier(
    supplier_id: int,
    fields: Mapping[str, Any] | Any,
    db_path: str | Path | None = None,
) -> bool:
    """Update a supplier's fields and return whether an ID was updated."""
    updates = _to_json_values(fields)
    with _open_suppliers_table(db_path) as table:
        updated_ids = table.update(updates, doc_ids=[supplier_id])
        return bool(updated_ids)


def delete_supplier(
    supplier_id: int,
    db_path: str | Path | None = None,
) -> bool:
    """Delete a supplier and return whether an ID was deleted."""
    with _open_suppliers_table(db_path) as table:
        deleted_ids = table.remove(doc_ids=[supplier_id])
        return bool(deleted_ids)


def remember_deleted_seed_supplier(
    name: str,
    country: str | Enum,
    db_path: str | Path | None = None,
) -> None:
    """Remember that a seed supplier was intentionally deleted."""
    country_value = _to_json_values(country)
    query = Query()
    with _open_deleted_seed_suppliers_table(db_path) as table:
        identity_matches = (query.name == name) & (query.country == country_value)
        if not table.contains(identity_matches):
            table.insert({"name": name, "country": country_value})


def seed_supplier_was_deleted(
    name: str,
    country: str | Enum,
    db_path: str | Path | None = None,
) -> bool:
    """Return whether a seed supplier identity was intentionally deleted."""
    country_value = _to_json_values(country)
    query = Query()
    with _open_deleted_seed_suppliers_table(db_path) as table:
        return table.contains(
            (query.name == name) & (query.country == country_value)
        )


def supplier_exists(
    name: str,
    country: str | Enum,
    db_path: str | Path | None = None,
) -> bool:
    """Check whether a supplier with the same name and country exists."""
    country_value = _to_json_values(country)
    query = Query()
    with _open_suppliers_table(db_path) as table:
        return table.contains(
            (query.name == name) & (query.country == country_value)
        )

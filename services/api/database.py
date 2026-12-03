import os
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

from tinydb import Query, TinyDB
from tinydb.table import Document

from models import Category, Country, Supplier, SupplierCreate
from seed_data import SUPPLIERS_SEED


DEFAULT_PATH = Path(__file__).resolve().parent / ".data" / "suppliers.json"
SEED_KEY = "trackflow_supplier_directory_v1"


def database_path() -> Path:
    return Path(os.environ.get("SUPPLIER_DB_PATH") or DEFAULT_PATH).expanduser().resolve()


def utc_timestamp() -> str:
    return datetime.now(UTC).isoformat()


class SupplierDirectory:
    """Own the TinyDB connection and serialize access within one API worker."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = TinyDB(path, encoding="utf-8", ensure_ascii=False, indent=2)
        self.suppliers = self.db.table("suppliers")
        self.metadata = self.db.table("metadata")
        self.lock = Lock()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    def seed(self) -> int:
        with self.lock:
            if self.metadata.contains(Query().key == SEED_KEY):
                return 0

            existing = {(row["name"], row["country"]) for row in self.suppliers.all()}
            timestamp = utc_timestamp()
            records = [
                {**SupplierCreate.model_validate(row).model_dump(mode="json"), "updated_at": timestamp}
                for row in SUPPLIERS_SEED
                if (row["name"], row["country"]) not in existing
            ]
            if records:
                self.suppliers.insert_multiple(records)
            # Keep initialization separate from row count so deleted seed data stays deleted.
            self.metadata.insert({"key": SEED_KEY})
            return len(records)

    def list(self, country: Country | None, category: Category | None) -> list[Supplier]:
        with self.lock:
            return [
                self._response(row)
                for row in self.suppliers.all()
                if (country is None or row["country"] == country)
                and (category is None or category in row["categories"])
            ]

    def get(self, supplier_id: int) -> Supplier | None:
        with self.lock:
            row = self.suppliers.get(doc_id=supplier_id)
            return self._response(row) if row is not None else None

    def create(self, supplier: SupplierCreate) -> Supplier:
        with self.lock:
            fields = {**supplier.model_dump(mode="json"), "updated_at": utc_timestamp()}
            supplier_id = self.suppliers.insert(fields)
            return Supplier(id=supplier_id, **fields)

    def update(self, supplier_id: int, fields: dict) -> Supplier | None:
        with self.lock:
            if "rate_per_shipment" in fields:
                fields = {**fields, "updated_at": utc_timestamp()}
            if not self.suppliers.update(fields, doc_ids=[supplier_id]):
                return None
            return self._response(self.suppliers.get(doc_id=supplier_id))

    def delete(self, supplier_id: int) -> bool:
        with self.lock:
            if not self.suppliers.contains(doc_id=supplier_id):
                return False
            self.suppliers.remove(doc_ids=[supplier_id])
            return True

    @staticmethod
    def _response(row: Document) -> Supplier:
        return Supplier(id=row.doc_id, **row)

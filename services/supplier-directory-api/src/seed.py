"""Seed the persistent supplier directory and report the inserted records."""

from __future__ import annotations

from src.suppliers.seeder import SUPPLIERS_SEED
from src.suppliers.service import SuppliersService


def main() -> None:
    """Seed the TinyDB supplier directory and print a clear summary."""
    service = SuppliersService()
    seeded = service.seed_if_empty()
    records = service.list_()

    if seeded:
        print(f"Seeded {seeded} suppliers.")
    else:
        print(f"Directory already contained data; seeded {len(records)} suppliers previously.")

    print(f"Directory total: {len(records)} suppliers ({len(SUPPLIERS_SEED)} in seed dataset).")
    for supplier in records:
        print(f"  {supplier['id']:>2}. {supplier['name']} — {supplier['country']}")


if __name__ == "__main__":
    main()

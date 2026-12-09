from database import get_all_suppliers, get_supplier_by_id, insert_supplier, update_supplier
from seed import SUPPLIERS_SEED, seed_suppliers


def test_first_seed_inserts_exactly_15_suppliers(tmp_path, capsys):
    db_path = tmp_path / "suppliers.json"

    inserted_count = seed_suppliers(db_path)

    assert inserted_count == 15
    assert len(get_all_suppliers(db_path)) == 15
    assert "Inserted 15 suppliers." in capsys.readouterr().out


def test_second_seed_inserts_zero_and_keeps_15_suppliers(tmp_path):
    db_path = tmp_path / "suppliers.json"

    assert seed_suppliers(db_path) == 15
    assert seed_suppliers(db_path) == 0
    assert len(get_all_suppliers(db_path)) == 15


def test_rerunning_seed_preserves_existing_rate_and_status(tmp_path):
    db_path = tmp_path / "suppliers.json"
    seed_suppliers(db_path)

    first_seed_record = SUPPLIERS_SEED[0]
    supplier = next(
        item
        for item in get_all_suppliers(db_path)
        if item["name"] == first_seed_record["name"]
    )
    update_supplier(
        supplier["id"],
        {"rate_per_unit": 99999.0, "status": "suspended"},
        db_path,
    )

    assert seed_suppliers(db_path) == 0

    preserved_supplier = get_supplier_by_id(supplier["id"], db_path)
    assert preserved_supplier["rate_per_unit"] == 99999.0
    assert preserved_supplier["status"] == "suspended"
    assert len(get_all_suppliers(db_path)) == 15


def test_seeded_supplier_fields_match_briefing_records(tmp_path):
    db_path = tmp_path / "suppliers.json"

    seed_suppliers(db_path)
    stored_suppliers = get_all_suppliers(db_path)

    for expected in SUPPLIERS_SEED:
        matching = next(
            supplier
            for supplier in stored_suppliers
            if supplier["name"] == expected["name"]
            and supplier["country"] == expected["country"]
        )
        for field, expected_value in expected.items():
            assert matching[field] == expected_value
        assert matching["updated_at"]

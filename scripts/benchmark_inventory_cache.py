import argparse
import os
import random
import secrets
import statistics
import tempfile
import time

os.environ["DATABASE_URL"] = ""


def populate(session, product_count, seed):
    from services.models import Ingredient, IngredientEntry, IngredientExit

    randomizer = random.Random(seed)
    products = [
        Ingredient(
            name=f"Ingrediente {index}", sku=f"TEST-{index:05}",
            unit=("kg", "litro", "unidad")[index % 3],
            category=("meat", "produce", "sauce", "beverage",
                      "packaging", "cleaning")[index % 6],
            country=("CO", "US")[index % 2],
        )
        for index in range(1, product_count + 1)
    ]
    session.add_all(products)
    session.flush()
    entries = [
        IngredientEntry(
            ingredient_id=product.id, quantity=randomizer.randint(20, 100),
            supplier_name=f"Proveedor {turn % 7}", location_id=(turn % 14) + 1,
            user_uuid="synthetic-user",
        )
        for product in products for turn in range(15)
    ]
    exits = [
        IngredientExit(
            ingredient_id=product.id, quantity=randomizer.randint(1, 10),
            reason=("consumption", "waste")[turn %
                                            2], location_id=(turn % 14) + 1,
            user_uuid="synthetic-user",
        )
        for product in products for turn in range(5)
    ]
    session.add_all(entries + exits)
    session.commit()


def main():
    from fastapi.testclient import TestClient
    from sqlalchemy.pool import StaticPool
    from sqlmodel import SQLModel, Session, create_engine

    from services.api.auth import storage
    from services.api.auth.security import create_access_token
    from services.api.main import app
    from services.database import get_db

    parser = argparse.ArgumentParser(
        description="Benchmark aislado en SQLite en memoria")
    parser.add_argument("--products", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.products < 1:
        parser.error("--products debe ser positivo")

    with tempfile.TemporaryDirectory(prefix="brasaland-benchmark-") as temp:
        os.environ["AUTH_DB_PATH"] = os.path.join(temp, "auth.json")
        os.environ["SUPPLIERS_DB_PATH"] = os.path.join(temp, "suppliers.json")
        os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(32)
        user = storage.create_user(
            "benchmark@example.invalid", "unused", "Benchmark")
        headers = {
            "Authorization": f"Bearer {create_access_token(user['id'])}"}
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            populate(session, args.products, args.seed)

        def isolated_db():
            with Session(engine) as session:
                yield session

        app.dependency_overrides[get_db] = isolated_db
        try:
            with TestClient(app) as client:
                print(
                    f"sqlite=memory seed={args.seed} products={args.products} "
                    f"entries={args.products * 15} exits={args.products * 5}"
                )
                for path, count in (
                    ("/inventory/products", 30),
                    ("/inventory/products?country=CO", 30),
                    ("/inventory/products/1", 60),
                ):
                    durations = []
                    for _ in range(count):
                        started = time.perf_counter()
                        response = client.get(path, headers=headers)
                        durations.append(
                            (time.perf_counter() - started) * 1000)
                        response.raise_for_status()
                    ordered = sorted(durations)
                    print(
                        f"{path}: n={count} cold={durations[0]:.3f}ms "
                        f"p50={statistics.median(ordered):.3f}ms "
                        f"p95={ordered[int(.95 * (count - 1))]:.3f}ms "
                        f"mean={statistics.mean(ordered):.3f}ms"
                    )
        finally:
            app.dependency_overrides.clear()
            engine.dispose()


if __name__ == "__main__":
    main()

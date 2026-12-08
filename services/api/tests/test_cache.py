from __future__ import annotations

import time

from cache import cache_clear, cache_get, cache_invalidate_prefix, cache_set
from conftest import auth_headers, login, register


def test_ttl_cache_expires_and_copies_values():
    cache_clear()
    original = {"items": [1, 2, 3]}
    cache_set("test:list", original, 0)
    assert cache_get("test:list") is None

    cache_set("test:list", original, 1)
    returned = cache_get("test:list")
    assert returned == original
    returned["items"].append(4)
    assert cache_get("test:list") == original


def test_ttl_cache_prefix_invalidation():
    cache_clear()
    cache_set("suppliers:list:all", [1], 30)
    cache_set("suppliers:list:usa", [2], 30)
    cache_set("inventory:products:list", [3], 30)

    cache_invalidate_prefix("suppliers:")

    assert cache_get("suppliers:list:all") is None
    assert cache_get("suppliers:list:usa") is None
    assert cache_get("inventory:products:list") == [3]


def test_supplier_write_invalidates_cached_list(client):
    cache_clear()
    register(client)
    headers = auth_headers(login(client))

    first = client.get("/suppliers", headers=headers)
    assert first.status_code == 200
    cached_count = len(first.json())

    created = client.post(
        "/suppliers",
        headers=headers,
        json={
            "name": "Cache vendor",
            "country": "USA",
            "categories": ["medical_supplies"],
            "monthly_rate": 100,
            "currency": "USD",
            "status": "active",
        },
    )
    assert created.status_code == 201

    second = client.get("/suppliers", headers=headers)
    assert second.status_code == 200
    assert len(second.json()) == cached_count + 1

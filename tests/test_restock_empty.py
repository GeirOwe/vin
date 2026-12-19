"""Adding a wine that already exists increases quantity instead of creating a row."""

import itertools
import secrets

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import Wine

PASSWORD = "Passord123"
_ips = (f"2001:db8::{n:x}" for n in itertools.count(200))


def new_client(**headers) -> TestClient:
    return TestClient(app, base_url="https://testserver", headers={"CF-Connecting-IP": next(_ips), **headers})


@pytest.fixture
def client():
    with new_client() as c:
        with engine.begin() as conn:
            for table in reversed(Base.metadata.sorted_tables):
                conn.execute(table.delete())
        yield c


@pytest.fixture
def secret(monkeypatch):
    value = secrets.token_urlsafe(32)
    monkeypatch.setenv("ADMIN_SECRET", value)
    return value


def create_user(client, secret, bruker_id):
    login = client.post("/api/drift/login", json={"secret": secret})
    assert login.status_code == 200, login.text
    response = client.post(
        "/api/drift/users",
        json={"bruker_id": bruker_id, "password": PASSWORD, "password_confirm": PASSWORD},
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_header(user_id: int, bruker_id: str) -> dict[str, str]:
    token = create_access_token(user_id=user_id, bruker_id=bruker_id)
    return {"Authorization": f"Bearer {token}"}


def set_quantity(wine_id: int, quantity: int) -> None:
    db = SessionLocal()
    wine = db.get(Wine, wine_id)
    wine.quantity = quantity
    db.commit()
    db.close()


def test_add_same_empty_wine_increases_quantity(client, secret):
    owner = create_user(client, secret, "restock-owner")
    other = create_user(client, secret, "restock-other")
    headers = auth_header(owner["id"], "restock-owner")
    other_headers = auth_header(other["id"], "restock-other")

    created = client.post(
        "/api/wines",
        json={"name": "Barolo Riserva", "type": "Red", "producer": "Gaja", "vintage": 2016, "quantity": 1},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    wine_id = created.json()["id"]
    set_quantity(wine_id, 0)

    other_empty = client.post(
        "/api/wines",
        json={"name": "Barolo Riserva", "type": "Red", "producer": "Gaja", "vintage": 2016, "quantity": 1},
        headers=other_headers,
    )
    assert other_empty.status_code == 201
    set_quantity(other_empty.json()["id"], 0)

    restock = client.post(
        "/api/wines",
        json={"name": "Barolo Riserva", "type": "Red", "producer": "Gaja", "vintage": 2016, "quantity": 2},
        headers=headers,
    )
    assert restock.status_code == 201, restock.text
    body = restock.json()
    assert body["id"] == wine_id
    assert body["quantity"] == 2
    assert body["restocked"] is True

    listed = client.get("/api/wines?quantity_filter=all", headers=headers)
    assert listed.status_code == 200
    assert [row["id"] for row in listed.json()] == [wine_id]

    different = client.post(
        "/api/wines",
        json={"name": "Barolo Riserva", "type": "Red", "producer": "Other", "vintage": 2016, "quantity": 1},
        headers=headers,
    )
    assert different.status_code == 201
    assert different.json()["id"] != wine_id
    assert different.json()["restocked"] is False

    again = client.post(
        "/api/wines",
        json={"name": "Barolo Riserva", "type": "Red", "producer": "Gaja", "vintage": 2016, "quantity": 3},
        headers=headers,
    )
    assert again.status_code == 201, again.text
    assert again.json()["id"] == wine_id
    assert again.json()["quantity"] == 5
    assert again.json()["restocked"] is True

    listed = client.get("/api/wines?quantity_filter=all", headers=headers)
    assert listed.status_code == 200
    assert sorted(row["id"] for row in listed.json()) == sorted([wine_id, different.json()["id"]])

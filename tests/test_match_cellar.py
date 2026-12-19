"""Ta ut matches only the signed-in user's in-stock bottles."""

import itertools
import secrets

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import User, Wine

PASSWORD = "Passord123"
_ips = (f"2001:db8::{n:x}" for n in itertools.count(100))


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


def add_wine(user_id: int, **fields) -> Wine:
    db = SessionLocal()
    wine = Wine(user_id=user_id, **fields)
    db.add(wine)
    db.commit()
    db.refresh(wine)
    db.close()
    return wine


def test_match_cellar_by_varenummer_and_name(client, secret):
    owner = create_user(client, secret, "takeout-owner")
    other = create_user(client, secret, "takeout-other")
    mine = add_wine(owner["id"], name="Barolo Riserva", producer="Gaja", vintage=2016, quantity=3, varenummer="21159501")
    add_wine(owner["id"], name="Chablis", producer="William Fevre", quantity=1)
    add_wine(owner["id"], name="Tom flaske", quantity=0, varenummer="99999999")
    add_wine(other["id"], name="Barolo Riserva", producer="Gaja", quantity=8, varenummer="21159501")

    headers = auth_header(owner["id"], "takeout-owner")

    by_code = client.post("/api/wines/match-cellar", json={"varenummer": "21159501"}, headers=headers)
    assert by_code.status_code == 200, by_code.text
    assert by_code.json()["matches"] == [{"id": mine.id, "name": "Barolo Riserva", "quantity": 3}]

    by_name = client.post(
        "/api/wines/match-cellar",
        json={"name": "Chablis", "producer": "William Fevre"},
        headers=headers,
    )
    assert by_name.status_code == 200, by_name.text
    names = [row["name"] for row in by_name.json()["matches"]]
    assert names == ["Chablis"]
    assert by_name.json()["matches"][0]["quantity"] == 1

    empty = client.post("/api/wines/match-cellar", json={"varenummer": "99999999"}, headers=headers)
    assert empty.status_code == 200
    assert empty.json()["matches"] == []

    consume = client.post(f"/api/wines/{mine.id}/consume", json={}, headers=headers)
    assert consume.status_code == 200, consume.text
    assert consume.json()["wine"]["quantity"] == 2

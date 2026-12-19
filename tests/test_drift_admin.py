import itertools
import logging
import secrets

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.api.endpoints import auth, drift
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import GrapeComposition, InventoryLog, TastingNote, User, Wine, WineFoodPairing

PASSWORD = "Passord123"
_ips = (f"2001:db8::{n:x}" for n in itertools.count(1))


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


@pytest.fixture
def frozen_clock(monkeypatch):
    now = [1_000.0]
    for limiter in (drift.login_limiter, auth.login_limiter):
        monkeypatch.setattr(limiter, "clock", lambda: now[0])
    return now


def admin_login(client, secret):
    response = client.post("/api/drift/login", json={"secret": secret})
    assert response.status_code == 200, response.text
    return response


def create_user(client, bruker_id):
    response = client.post(
        "/api/drift/users",
        json={"bruker_id": bruker_id, "password": PASSWORD, "password_confirm": PASSWORD},
    )
    assert response.status_code == 201, response.text
    return response.json()


def assert_private(response):
    assert response.headers["x-robots-tag"] == "noindex, nofollow"
    assert response.headers["cache-control"] == "no-store"


ADMIN_ROUTES = [
    ("GET", "/drift"),
    ("GET", "/api/drift/users"),
    ("POST", "/api/drift/users"),
    ("DELETE", "/api/drift/users/1"),
    ("POST", "/api/drift/login"),
    ("GET", "/api/drift/login"),
    ("POST", "/api/drift/logout"),
]


@pytest.mark.parametrize("value", [None, "", "   "])
def test_admin_routes_are_404_without_admin_secret(client, monkeypatch, value):
    if value is None:
        monkeypatch.delenv("ADMIN_SECRET", raising=False)
    else:
        monkeypatch.setenv("ADMIN_SECRET", value)
    for method, path in ADMIN_ROUTES:
        response = client.request(method, path, json={"secret": value or ""})
        assert response.status_code == 404, (method, path)
        assert "set-cookie" not in response.headers
        assert_private(response)


def test_removing_or_rotating_the_secret_revokes_the_cookie(client, secret, monkeypatch):
    admin_login(client, secret)
    assert client.get("/api/drift/users").status_code == 200

    monkeypatch.delenv("ADMIN_SECRET")
    assert client.get("/api/drift/users").status_code == 404

    monkeypatch.setenv("ADMIN_SECRET", secrets.token_urlsafe(32))
    assert client.get("/api/drift/users").status_code == 401


def test_wrong_secret_is_rejected_and_logged_without_the_secret(client, secret, caplog):
    wrong = secrets.token_urlsafe(32)
    with caplog.at_level(logging.INFO):
        response = client.post("/api/drift/login", json={"secret": wrong})
    assert response.status_code == 401
    assert "set-cookie" not in response.headers
    assert_private(response)
    assert client.get("/api/drift/users").status_code == 401
    assert f"drift login failed ip={client.headers['cf-connecting-ip']}" in caplog.text
    assert wrong not in caplog.text and secret not in caplog.text


def test_login_sets_a_strict_short_lived_cookie_and_logout_clears_it(client, secret, caplog):
    page = client.get("/drift")
    assert page.status_code == 200
    assert "text/html" in page.headers["content-type"]
    assert_private(page)

    with caplog.at_level(logging.INFO):
        response = admin_login(client, secret)
    attributes = [part.strip().lower() for part in response.headers["set-cookie"].split(";")]
    assert {"httponly", "secure", "samesite=strict", "path=/api/drift", "max-age=900"} <= set(attributes)
    assert_private(response)
    cookie = response.cookies[drift.COOKIE_NAME]
    assert cookie not in caplog.text and secret not in caplog.text

    users = client.get("/api/drift/users")
    assert users.status_code == 200
    assert_private(users)

    logout = client.post("/api/drift/logout", json={})
    assert logout.status_code == 200
    assert "max-age=0" in logout.headers["set-cookie"].lower()
    assert client.get("/api/drift/users").status_code == 401


def test_admin_cookie_and_user_token_are_not_interchangeable(client, secret):
    admin_cookie = admin_login(client, secret).cookies[drift.COOKIE_NAME]
    create_user(client, "anna")
    token = client.post("/api/auth/login", json={"bruker_id": "anna", "password": PASSWORD}).json()["access_token"]

    with new_client(Authorization=f"Bearer {token}") as user_client:
        assert user_client.get("/api/drift/users").status_code == 401
        user_client.cookies.set(drift.COOKIE_NAME, token, path="/api/drift")
        assert user_client.get("/api/drift/users").status_code == 401
        user_client.headers["Authorization"] = f"Bearer {admin_cookie}"
        assert user_client.get("/api/auth/me").status_code == 401


def test_mutations_require_json_and_no_get_mutates(client, secret):
    assert client.post("/api/drift/login", data={"secret": secret}).status_code == 415
    admin_login(client, secret)
    user = create_user(client, "anna")

    text = {"Content-Type": "text/plain"}
    body = '{"bruker_id": "berit", "password": "Passord123", "password_confirm": "Passord123"}'
    assert client.post("/api/drift/users", content=body, headers=text).status_code == 415
    assert client.request("DELETE", f"/api/drift/users/{user['id']}", content='{"bruker_id": "anna"}', headers=text).status_code == 415
    assert client.post("/api/drift/logout", data={}).status_code == 415
    assert client.get("/api/drift/logout").status_code == 405
    assert client.get(f"/api/drift/users/{user['id']}").status_code == 405
    assert [u["bruker_id"] for u in client.get("/api/drift/users").json()] == ["anna"]


def test_created_user_can_log_in_and_duplicates_conflict(client, secret, caplog):
    admin_login(client, secret)
    with caplog.at_level(logging.INFO):
        user = create_user(client, "  anna  ")
    assert user["bruker_id"] == "anna" and user["wine_count"] == 0
    assert f"drift user created bruker_id=anna ip={client.headers['cf-connecting-ip']}" in caplog.text
    assert PASSWORD not in caplog.text

    duplicate = client.post(
        "/api/drift/users",
        json={"bruker_id": "anna", "password": PASSWORD, "password_confirm": PASSWORD},
    )
    assert duplicate.status_code == 409

    login = client.post("/api/auth/login", json={"bruker_id": "anna", "password": PASSWORD})
    assert login.status_code == 200
    assert login.json()["bruker_id"] == "anna"


def _seed_cellar(db, owner: User, label: str) -> Wine:
    wine = Wine(name=f"{label} Barolo", owner=owner, quantity=2)
    wine.grape_compositions.append(GrapeComposition(grape_variety="Nebbiolo", percentage=100))
    wine.inventory_logs.append(InventoryLog(change_type="purchase", quantity_change=2, new_quantity=2))
    wine.food_pairings.append(WineFoodPairing(code="E", name="Storfe"))
    db.add(wine)
    db.flush()
    db.add(TastingNote(wine_id=wine.id, user_id=owner.id, rating=8))
    return wine


def _rows_touching(db, user_id: int, wine_ids: list[int]) -> dict[str, int]:
    counts = {
        "users": db.scalar(select(func.count()).select_from(User).where(User.id == user_id)),
        "wines": db.scalar(select(func.count()).select_from(Wine).where(Wine.user_id == user_id)),
        "tasting_notes_by_user": db.scalar(
            select(func.count()).select_from(TastingNote).where(TastingNote.user_id == user_id)
        ),
    }
    for model in (GrapeComposition, InventoryLog, TastingNote, WineFoodPairing):
        counts[model.__tablename__] = db.scalar(
            select(func.count()).select_from(model).where(model.wine_id.in_(wine_ids))
        )
    return counts


def test_delete_needs_matching_bruker_id_and_leaves_no_orphans(client, secret, caplog):
    admin_login(client, secret)
    victim = create_user(client, "victim")
    keeper = create_user(client, "keeper")
    with SessionLocal() as db:
        victim_user, keeper_user = db.get(User, victim["id"]), db.get(User, keeper["id"])
        victim_wines = [_seed_cellar(db, victim_user, "Victim").id, _seed_cellar(db, victim_user, "Victim 2").id]
        keeper_wine = _seed_cellar(db, keeper_user, "Keeper").id
        db.add(TastingNote(wine_id=keeper_wine, user_id=victim_user.id, rating=5))
        db.commit()
        keeper_before = _rows_touching(db, keeper["id"], [keeper_wine])

    listed = {u["bruker_id"]: u["wine_count"] for u in client.get("/api/drift/users").json()}
    assert listed == {"keeper": 1, "victim": 2}

    url = f"/api/drift/users/{victim['id']}"
    assert client.request("DELETE", url, json={"bruker_id": "keeper"}).status_code == 400
    assert client.request("DELETE", url, json={}).status_code == 422
    with SessionLocal() as db:
        assert _rows_touching(db, victim["id"], victim_wines)["wines"] == 2

    with caplog.at_level(logging.INFO):
        assert client.request("DELETE", url, json={"bruker_id": "victim"}).status_code == 204
    assert f"drift user deleted bruker_id=victim wines=2 ip={client.headers['cf-connecting-ip']}" in caplog.text
    assert client.request("DELETE", url, json={"bruker_id": "victim"}).status_code == 404

    with SessionLocal() as db:
        assert set(_rows_touching(db, victim["id"], victim_wines).values()) == {0}
        keeper_after = _rows_touching(db, keeper["id"], [keeper_wine])
    keeper_before["tasting_notes"] -= 1
    assert keeper_after == keeper_before
    assert [u["bruker_id"] for u in client.get("/api/drift/users").json()] == ["keeper"]


def test_admin_login_allows_five_attempts_per_ten_minutes_per_ip(client, secret, frozen_clock):
    for _ in range(5):
        assert client.post("/api/drift/login", json={"secret": "wrong"}).status_code == 401

    frozen_clock[0] += 60
    blocked = client.post("/api/drift/login", json={"secret": secret})
    assert blocked.status_code == 429
    assert blocked.headers["retry-after"] == "540"
    assert "set-cookie" not in blocked.headers
    assert_private(blocked)

    with new_client() as other_ip:
        admin_login(other_ip, secret)

    frozen_clock[0] += 540
    admin_login(client, secret)


def test_user_login_allows_five_attempts_per_ten_minutes_per_ip(client, secret, frozen_clock, caplog):
    admin_login(client, secret)
    create_user(client, "anna")
    with caplog.at_level(logging.INFO):
        for _ in range(5):
            response = client.post("/api/auth/login", json={"bruker_id": "anna", "password": "feil-passord"})
            assert response.status_code == 401
    assert f"auth login failed ip={client.headers['cf-connecting-ip']}" in caplog.text
    assert "feil-passord" not in caplog.text

    blocked = client.post("/api/auth/login", json={"bruker_id": "anna", "password": PASSWORD})
    assert blocked.status_code == 429
    assert blocked.headers["retry-after"] == "600"

    frozen_clock[0] += 600
    assert client.post("/api/auth/login", json={"bruker_id": "anna", "password": PASSWORD}).status_code == 200


def test_rate_limit_ignores_client_supplied_forwarded_for(client, secret):
    with TestClient(app, base_url="https://testserver") as no_cf:
        statuses = [
            no_cf.post(
                "/api/drift/login",
                json={"secret": "wrong"},
                headers={"X-Forwarded-For": f"198.51.100.{n}", "CF-Connecting-IP": "not-an-ip"},
            ).status_code
            for n in range(6)
        ]
    assert statuses == [401] * 5 + [429]


def test_self_signup_routes_are_gone_without_redirect(client, secret):
    signup = client.post(
        "/api/auth/register",
        json={"bruker_id": "anna", "password": PASSWORD, "password_confirm": PASSWORD},
        follow_redirects=False,
    )
    page = client.get("/registrer", follow_redirects=False)
    for response in (signup, page):
        assert response.status_code == 404
        assert "location" not in response.headers
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0


def test_cors_never_allows_credentials(client):
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-credentials" not in response.headers

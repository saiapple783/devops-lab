from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_list_items():
    r = client.get("/items")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_get_item_found():
    r = client.get("/items/1")
    assert r.status_code == 200
    assert r.json()["name"] == "router"


def test_get_item_missing():
    r = client.get("/items/999")
    assert r.status_code == 404

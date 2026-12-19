from app.database import SessionLocal
from app.models.bookmark import Bookmark


def test_duplicate_returns_200_and_same_bookmark(client):
    first = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/a"}
    )
    assert first.status_code == 201

    second = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/a"}
    )
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]


def test_duplicate_uses_normalized_url(client):
    first = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "HTTPS://EXAMPLE.COM/a"}
    )
    second = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/a"}
    )
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]


def test_only_one_row_after_duplicate(client):
    client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/a"})
    client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/a"})
    with SessionLocal() as db:
        assert db.query(Bookmark).count() == 1


def test_path_case_is_preserved_so_not_duplicate(client):
    first = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/Products"}
    )
    second = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/products"}
    )
    assert second.status_code == 201
    assert second.json()["id"] != first.json()["id"]


def test_different_callers_can_share_url(client):
    first = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/shared"}
    )
    second = client.post(
        "/bookmarks", headers={"X-User-Id": "u2"}, json={"url": "https://example.com/shared"}
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["id"] != first.json()["id"]
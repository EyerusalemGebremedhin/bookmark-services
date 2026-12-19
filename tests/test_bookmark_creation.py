from app.database import SessionLocal
from app.models.bookmark import Bookmark


def test_create_valid_bookmark(client):
    response = client.post(
        "/bookmarks",
        headers={"X-User-Id": "user-1"},
        json={"url": "https://example.com/page"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["user_id"] == "user-1"
    assert body["url"] == "https://example.com/page"
    assert "id" in body
    assert "created_at" in body

    with SessionLocal() as db:
        rows = db.query(Bookmark).all()
        assert len(rows) == 1
        assert rows[0].url == "https://example.com/page"
        assert rows[0].user_id == "user-1"
def test_list_empty_for_new_user(client):
    response = client.get("/bookmarks", headers={"X-User-Id": "u1"})
    assert response.status_code == 200
    assert response.json() == []


def test_list_returns_only_own_bookmarks(client):
    client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/a"})
    client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/b"})
    client.post("/bookmarks", headers={"X-User-Id": "u2"}, json={"url": "https://example.com/c"})

    response = client.get("/bookmarks", headers={"X-User-Id": "u1"})
    assert response.status_code == 200
    urls = {b["url"] for b in response.json()}
    assert urls == {"https://example.com/a", "https://example.com/b"}


def test_get_existing_bookmark(client):
    created = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/a"}
    ).json()
    response = client.get(f"/bookmarks/{created['id']}", headers={"X-User-Id": "u1"})
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]
    assert response.json()["url"] == "https://example.com/a"


def test_get_nonexistent_returns_404(client):
    response = client.get("/bookmarks/9999", headers={"X-User-Id": "u1"})
    assert response.status_code == 404
    assert response.json()["error"] == "not_found"


def test_cannot_get_another_users_bookmark(client):
    created = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/secret"}
    ).json()
    response = client.get(f"/bookmarks/{created['id']}", headers={"X-User-Id": "u2"})
    assert response.status_code == 404
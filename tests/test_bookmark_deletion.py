def test_delete_existing_bookmark(client):
    created = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/a"}
    ).json()
    response = client.delete(f"/bookmarks/{created['id']}", headers={"X-User-Id": "u1"})
    assert response.status_code == 204

    after = client.get(f"/bookmarks/{created['id']}", headers={"X-User-Id": "u1"})
    assert after.status_code == 404


def test_delete_nonexistent_returns_404(client):
    response = client.delete("/bookmarks/9999", headers={"X-User-Id": "u1"})
    assert response.status_code == 404


def test_cannot_delete_another_users_bookmark(client):
    created = client.post(
        "/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://example.com/keep"}
    ).json()
    response = client.delete(f"/bookmarks/{created['id']}", headers={"X-User-Id": "u2"})
    assert response.status_code == 404

    still_there = client.get(f"/bookmarks/{created['id']}", headers={"X-User-Id": "u1"})
    assert still_there.status_code == 200
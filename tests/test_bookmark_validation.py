import pytest


def test_missing_url_returns_400(client):
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={})
    assert response.status_code == 400
    assert response.json()["error"] == "validation_failed"
    assert "url" in response.json()["fields"]


def test_empty_url_returns_400(client):
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": ""})
    assert response.status_code == 400
    assert response.json()["fields"]["url"] == "must not be empty"


def test_whitespace_url_returns_400(client):
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "   "})
    assert response.status_code == 400
    assert response.json()["fields"]["url"] == "must not be empty"


def test_non_string_url_returns_400(client):
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": 123})
    assert response.status_code == 400
    assert "string" in response.json()["fields"]["url"]


def test_invalid_url_returns_400(client):
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "notaurl"})
    assert response.status_code == 400
    assert "http" in response.json()["fields"]["url"]


def test_url_without_host_returns_400(client):
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "https://"})
    assert response.status_code == 400
    assert "host" in response.json()["fields"]["url"]


def test_unsupported_scheme_returns_400(client):
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": "ftp://example.com/a"})
    assert response.status_code == 400


def test_url_too_long_returns_400(client):
    url = "https://example.com/" + ("a" * (2001 - len("https://example.com/")))
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": url})
    assert response.status_code == 400
    assert "2000" in response.json()["fields"]["url"]


def test_url_exactly_2000_chars_is_accepted(client):
    url = "https://example.com/" + ("a" * (2000 - len("https://example.com/")))
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": url})
    assert response.status_code == 201


def test_unknown_field_returns_400(client):
    response = client.post(
        "/bookmarks",
        headers={"X-User-Id": "u1"},
        json={"url": "https://example.com", "is_admin": True},
    )
    assert response.status_code == 400
    assert "is_admin" in response.json()["fields"]


def test_multiple_invalid_fields_returned_together(client):
    response = client.post(
        "/bookmarks",
        headers={"X-User-Id": "u1"},
        json={"url": "bad", "extra": 1},
    )
    assert response.status_code == 400
    fields = response.json()["fields"]
    assert "url" in fields
    assert "extra" in fields


def test_malformed_json_returns_400(client):
    response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, content="{not json")
    assert response.status_code == 400
    assert response.json()["error"] == "validation_failed"


def test_missing_user_id_returns_400(client):
    response = client.post("/bookmarks", json={"url": "https://example.com"})
    assert response.status_code == 400
    assert "X-User-Id" in response.json()["fields"]


def test_no_validation_error_produces_500(client):
    payloads = [{}, {"url": ""}, {"url": "bad"}, {"url": 5}, {"url": "https://", "x": 1}]
    for payload in payloads:
        response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json=payload)
        assert response.status_code == 400, (payload, response.status_code)

def test_control_characters_in_url_return_400(client):
    for bad in ["https://example.com/a\u0000b", "https://example.com/a\nb", "https://example.com/a\tb"]:
        response = client.post("/bookmarks", headers={"X-User-Id": "u1"}, json={"url": bad})
        assert response.status_code == 400, bad
        assert "control" in response.json()["fields"]["url"]

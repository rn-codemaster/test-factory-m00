"""B3: signed in, click "Sign out" -> session ends, / sends you to sign-in again."""

from urllib.parse import parse_qs, urlparse

import pytest

from conftest import build_app, make_id_token, session_data, start_login

USER = {"sub": "user-123", "name": "Test User", "email": "test.user@example.com"}


def sign_in(client):
    with client.session_transaction() as sess:
        sess["user"] = dict(USER)
        sess["id_token"] = "header.payload.signature"


def test_b3_signed_in_page_shows_name_email_and_sign_out(client):
    sign_in(client)
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Test User" in body
    assert "test.user@example.com" in body
    assert 'method="post" action="/logout"' in body
    assert "Sign out" in body


@pytest.mark.parametrize("method", ["post", "get"])
def test_b3_logout_then_root_redirects_to_login(client, method):
    sign_in(client)
    resp = getattr(client, method)("/logout")
    assert resp.status_code == 302
    location = urlparse(resp.headers["Location"])
    # Provider has end_session_endpoint: we go there with the id_token_hint.
    assert location.path == "/application/o/test-factory/end-session/"
    assert parse_qs(location.query)["id_token_hint"] == ["header.payload.signature"]
    assert session_data(client) == {}

    resp = client.get("/")
    assert resp.status_code == 302
    assert urlparse(resp.headers["Location"]).path == "/login"


def test_b3_logout_without_end_session_endpoint_goes_home(signing_key):
    client = build_app(signing_key, end_session=False).test_client()
    sign_in(client)
    resp = client.post("/logout")
    assert resp.status_code == 302
    assert urlparse(resp.headers["Location"]).path == "/"
    assert session_data(client) == {}
    resp = client.get("/")
    assert urlparse(resp.headers["Location"]).path == "/login"


def test_b3_full_sign_in_then_sign_out(client, signing_key, monkeypatch):
    """Positive control for B5: a valid callback signs in; logout undoes it."""
    state, nonce = start_login(client)
    token = {
        "access_token": "access",
        "token_type": "Bearer",
        "id_token": make_id_token(signing_key, nonce),
    }
    oidc = client.application.extensions["oidc_client"]
    monkeypatch.setattr(oidc, "fetch_access_token", lambda **kwargs: dict(token))

    resp = client.get(f"/callback?code=good-code&state={state}")
    assert resp.status_code == 302
    assert urlparse(resp.headers["Location"]).path == "/"
    assert session_data(client)["user"]["email"] == "test.user@example.com"
    assert "Test User" in client.get("/").get_data(as_text=True)

    client.post("/logout")
    assert urlparse(client.get("/").headers["Location"]).path == "/login"


def test_user_data_is_html_escaped(client):
    with client.session_transaction() as sess:
        sess["user"] = {"sub": "x", "name": "<script>alert(1)</script>", "email": "a@b"}
    body = client.get("/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;" in body


def test_session_cookie_is_httponly_and_samesite_lax(client):
    sign_in(client)
    client.get("/login")  # writes the session (stores state)
    cookie = client.get_cookie("session")
    assert cookie is not None
    assert cookie.http_only
    assert cookie.same_site == "Lax"

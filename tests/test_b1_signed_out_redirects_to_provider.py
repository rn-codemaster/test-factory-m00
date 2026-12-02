"""B1: not signed in, open / -> sent to the Authentik sign-in (authorize) page."""

from urllib.parse import parse_qs, urlparse

from conftest import CLIENT_ID


def test_b1_root_redirects_to_login(client):
    resp = client.get("/")
    assert resp.status_code == 302
    assert urlparse(resp.headers["Location"]).path == "/login"


def test_b1_root_ends_at_provider_authorize_url(client):
    resp = client.get("/", follow_redirects=False)
    resp = client.get(resp.headers["Location"])  # /login
    assert resp.status_code == 302

    location = urlparse(resp.headers["Location"])
    assert f"{location.scheme}://{location.netloc}{location.path}" == (
        "http://localhost:9000/application/o/authorize/"
    )
    query = parse_qs(location.query)
    assert query["response_type"] == ["code"]
    assert query["client_id"] == [CLIENT_ID]
    assert query["redirect_uri"] == ["http://localhost:8000/callback"]
    assert set(query["scope"][0].split()) == {"openid", "email", "profile"}
    assert query["state"][0]
    assert query["nonce"][0]
    assert query["code_challenge_method"] == ["S256"]

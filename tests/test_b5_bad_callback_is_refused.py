"""B5: a callback with a bad or tampered state or token is refused with an
error page; the user is not signed in and the session stays empty."""

import base64
import json

import pytest

from conftest import make_id_token, session_data, start_login


def use_token(client, monkeypatch, token):
    """Mock the code-for-token exchange (no network)."""
    oidc = client.application.extensions["oidc_client"]

    def fake_fetch(**kwargs):
        return dict(token)

    monkeypatch.setattr(oidc, "fetch_access_token", fake_fetch)


def assert_refused(client, resp):
    assert 400 <= resp.status_code < 500
    body = resp.get_data(as_text=True)
    assert "Sign-in failed" in body
    assert "Traceback" not in body
    assert session_data(client) == {}
    # Still not signed in.
    assert client.get("/").status_code == 302


def test_b5_missing_state_is_refused(client, monkeypatch, signing_key):
    _, nonce = start_login(client)
    use_token(client, monkeypatch, {"access_token": "a", "token_type": "Bearer",
                                    "id_token": make_id_token(signing_key, nonce)})
    assert_refused(client, client.get("/callback?code=some-code"))


def test_b5_mismatched_state_is_refused(client, monkeypatch, signing_key):
    _, nonce = start_login(client)
    use_token(client, monkeypatch, {"access_token": "a", "token_type": "Bearer",
                                    "id_token": make_id_token(signing_key, nonce)})
    assert_refused(client, client.get("/callback?code=some-code&state=not-the-real-state"))


def test_b5_callback_without_login_is_refused(client):
    assert_refused(client, client.get("/callback?code=some-code&state=anything"))


def test_b5_provider_error_is_refused(client):
    state, _ = start_login(client)
    assert_refused(client, client.get(f"/callback?error=access_denied&state={state}"))


def _tamper_payload(id_token):
    header, payload, signature = id_token.split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    claims["email"] = "attacker@example.com"
    new_payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"{header}.{new_payload}.{signature}"


@pytest.mark.parametrize(
    "case",
    [
        "signed_by_wrong_key",
        "payload_modified",
        "wrong_nonce",
        "wrong_issuer",
        "wrong_audience",
        "expired",
        "not_a_jwt",
        "missing_id_token",
    ],
)
def test_b5_tampered_or_invalid_token_is_refused(
    client, monkeypatch, signing_key, attacker_key, case
):
    state, nonce = start_login(client)
    id_token = {
        "signed_by_wrong_key": lambda: make_id_token(attacker_key, nonce),
        "payload_modified": lambda: _tamper_payload(make_id_token(signing_key, nonce)),
        "wrong_nonce": lambda: make_id_token(signing_key, "some-other-nonce"),
        "wrong_issuer": lambda: make_id_token(signing_key, nonce, iss="http://evil.example/"),
        "wrong_audience": lambda: make_id_token(signing_key, nonce, aud="another-client"),
        "expired": lambda: make_id_token(signing_key, nonce, exp=1, iat=0),
        "not_a_jwt": lambda: "garbage",
        "missing_id_token": lambda: None,
    }[case]()
    token = {"access_token": "a", "token_type": "Bearer"}
    if id_token is not None:
        token["id_token"] = id_token
    use_token(client, monkeypatch, token)

    assert_refused(client, client.get(f"/callback?code=some-code&state={state}"))

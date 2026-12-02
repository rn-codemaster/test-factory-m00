"""Shared fixtures for the M-01 login tests. The OIDC provider is mocked:
static metadata and a locally generated signing key, no network."""

import time
from urllib.parse import parse_qs, urlparse

import pytest
import requests
from joserfc import jwt
from joserfc.jwk import RSAKey

from login_app import create_app

ISSUER = "http://localhost:9000/application/o/test-factory/"
CLIENT_ID = "test-client-id"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("tests must not use the network")

    monkeypatch.setattr(requests.Session, "request", refuse)


@pytest.fixture(scope="session")
def signing_key():
    return RSAKey.generate_key(2048, parameters={"kid": "provider-key"})


@pytest.fixture(scope="session")
def attacker_key():
    # Same kid as the real key, different key material.
    return RSAKey.generate_key(2048, parameters={"kid": "provider-key"})


def make_metadata(signing_key, end_session=True):
    metadata = {
        "issuer": ISSUER,
        "authorization_endpoint": "http://localhost:9000/application/o/authorize/",
        "token_endpoint": "http://localhost:9000/application/o/token/",
        "jwks": {"keys": [signing_key.as_dict(private=False)]},
        "id_token_signing_alg_values_supported": ["RS256"],
    }
    if end_session:
        metadata["end_session_endpoint"] = (
            "http://localhost:9000/application/o/test-factory/end-session/"
        )
    return metadata


def build_app(signing_key, end_session=True):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only",
            "OIDC_CLIENT_ID": CLIENT_ID,
            "OIDC_CLIENT_SECRET": "test-only",
            "OIDC_METADATA": make_metadata(signing_key, end_session),
            "OIDC_REDIRECT_URI": "http://localhost:8000/callback",
        }
    )
    return app


@pytest.fixture
def app(signing_key):
    return build_app(signing_key)


@pytest.fixture
def client(app):
    return app.test_client()


def make_id_token(key, nonce, **overrides):
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "sub": "user-123",
        "aud": CLIENT_ID,
        "iat": now,
        "exp": now + 300,
        "nonce": nonce,
        "name": "Test User",
        "email": "test.user@example.com",
    }
    claims.update(overrides)
    return jwt.encode({"alg": "RS256", "kid": key.kid}, claims, key)


def start_login(client):
    """GET /login and return (state, nonce) from the authorize redirect."""
    resp = client.get("/login")
    assert resp.status_code == 302
    query = parse_qs(urlparse(resp.headers["Location"]).query)
    return query["state"][0], query["nonce"][0]


def session_data(client):
    with client.session_transaction() as sess:
        return dict(sess)

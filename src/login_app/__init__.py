"""M-01 TEST: a tiny Flask app that signs people in through Authentik (OIDC).

Routes:
    /          signed in: shows name, email and a "Sign out" button
               signed out: redirects to /login
    /login     redirects to Authentik's authorize endpoint
    /callback  Authentik sends the browser back here; Authlib checks the
               state, exchanges the code and validates the ID token
    /logout    POST (the button) or GET: clears the session, then goes to
               Authentik's end_session_endpoint if it has one, else to /

Run (from the repo root): PYTHONPATH=src python -m login_app
"""

import os

from authlib.common.urls import add_params_to_uri
from authlib.integrations.flask_client import OAuth
from flask import Flask, redirect, render_template, session, url_for

PLACEHOLDER = "CHANGE_ME"

REQUIRED_SETTINGS = ("SECRET_KEY", "OIDC_CLIENT_ID", "OIDC_CLIENT_SECRET")


def _settings_from_env():
    return {
        "SECRET_KEY": os.environ.get("FLASK_SECRET_KEY"),
        "OIDC_CLIENT_ID": os.environ.get("OIDC_CLIENT_ID"),
        "OIDC_CLIENT_SECRET": os.environ.get("OIDC_CLIENT_SECRET"),
        "OIDC_METADATA_URL": os.environ.get("OIDC_METADATA_URL"),
        "OIDC_REDIRECT_URI": os.environ.get(
            "OIDC_REDIRECT_URI", "http://localhost:8000/callback"
        ),
    }


def _is_set(value):
    return bool(value) and not str(value).startswith(PLACEHOLDER)


def create_app(config=None):
    """Build the Flask app.

    Settings come from environment variables (see .env.example). Tests pass
    ``config`` to override them; ``OIDC_METADATA`` (a dict) can replace
    ``OIDC_METADATA_URL`` so no network call is made for provider metadata.
    """
    app = Flask(__name__)
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        OIDC_METADATA=None,
    )
    app.config.update(_settings_from_env())
    if config:
        app.config.update(config)

    missing = [k for k in REQUIRED_SETTINGS if not _is_set(app.config.get(k))]
    if not app.config["OIDC_METADATA"] and not _is_set(app.config.get("OIDC_METADATA_URL")):
        missing.append("OIDC_METADATA_URL")
    if missing:
        names = ["FLASK_SECRET_KEY" if k == "SECRET_KEY" else k for k in missing]
        raise RuntimeError(
            "Missing settings: " + ", ".join(names)
            + ". Fill them in .env (see .env.example and the README)."
        )

    oauth = OAuth(app)
    client_settings = {
        "client_id": app.config["OIDC_CLIENT_ID"],
        "client_secret": app.config["OIDC_CLIENT_SECRET"],
        "client_kwargs": {"scope": "openid email profile", "code_challenge_method": "S256"},
    }
    if app.config["OIDC_METADATA"]:
        # Static provider metadata (used by tests): no metadata download.
        client_settings.update(dict(app.config["OIDC_METADATA"]))
    else:
        client_settings["server_metadata_url"] = app.config["OIDC_METADATA_URL"]
    oidc = oauth.register("oidc", **client_settings)
    app.extensions["oidc_client"] = oidc

    @app.get("/")
    def home():
        user = session.get("user")
        if not user:
            return redirect(url_for("login"))
        return render_template("home.html", user=user)

    @app.get("/login")
    def login():
        return oidc.authorize_redirect(app.config["OIDC_REDIRECT_URI"])

    @app.get("/callback")
    def callback():
        try:
            # Authlib checks state (against the session), exchanges the code
            # (with the PKCE verifier), and validates the ID token signature,
            # issuer, audience, expiry and nonce.
            token = oidc.authorize_access_token()
            userinfo = token.get("userinfo")
            if not userinfo or not userinfo.get("sub"):
                raise ValueError("no validated ID token in the response")
        except Exception:  # any failure: refuse, keep the session empty
            session.clear()
            return render_template("error.html"), 400

        session.clear()
        session["user"] = {
            "sub": userinfo["sub"],
            "name": userinfo.get("name") or userinfo.get("preferred_username") or "",
            "email": userinfo.get("email") or "",
        }
        session["id_token"] = token.get("id_token")
        return redirect(url_for("home"))

    @app.route("/logout", methods=["GET", "POST"])
    def logout():
        id_token = session.get("id_token")
        session.clear()
        try:
            end_session = oidc.load_server_metadata().get("end_session_endpoint")
        except Exception:
            end_session = None
        if end_session:
            params = {"id_token_hint": id_token} if id_token else {}
            return redirect(add_params_to_uri(end_session, params))
        return redirect(url_for("home"))

    return app

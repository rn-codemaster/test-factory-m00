# test-factory-m00

**This is a TEST dry run. It is not part of the real ProMac platform.**

M-00 TEST: factory rails + a tiny board-feet calculator. See `docs/briefs/M-00.md`.

## Get board feet (one command)

From the repo root:

```
PYTHONPATH=src python3 -m board_feet 2 6 12
```

Prints `12.0`. Arguments are thickness (inches), width (inches), length (feet), and an optional quantity:

```
PYTHONPATH=src python3 -m board_feet 2 6 12 10
```

Prints `120.0`.

## Run the tests

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

## Run the login test

M-01 TEST (see `docs/briefs/M-01.md`). Authentik (an open-source login server) runs in Docker on your own computer, and a small Flask app at http://localhost:8000 signs you in through it with OIDC. Everything stays on this computer: every port is bound to `127.0.0.1`, nothing is opened on your router.

Commands are shown for **Windows 11 (PowerShell)** and **Linux (bash)**. Run them from the repo folder.

### 1. Check Docker

Install Docker Desktop (Windows) or Docker Engine with the Compose plugin (Linux), then:

```
docker version
docker compose version
```

Both must print versions without errors. On Windows, Docker Desktop's **Docker VMM** backend and its **WSL 2** backend both work; nothing in this test depends on which one you pick. On Linux, if you get "permission denied", add yourself to the `docker` group (then log out and back in) or prefix the Docker commands with `sudo`.

> Options: Authentik could later run on a cloud server instead of your computer. The web app only needs a different `OIDC_METADATA_URL` and a matching redirect URI (HTTPS). That is out of scope for this test (no cloud services) and would need its own brief.

### 2. Create `.env` with fresh secrets

`.env` holds your real passwords and keys. It is git-ignored; never commit it. `.env.example` is the committed template with `CHANGE_ME` placeholders.

Windows (PowerShell):

```powershell
Copy-Item .env.example .env
function New-Secret { $b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); -join ($b | ForEach-Object { $_.ToString('x2') }) }
foreach ($name in 'PG_PASS','AUTHENTIK_SECRET_KEY','FLASK_SECRET_KEY') {
  (Get-Content .env) -replace "^$name=.*", "$name=$(New-Secret)" | Set-Content .env
}
Select-String CHANGE_ME .env
```

Linux (bash):

```bash
cp .env.example .env
for name in PG_PASS AUTHENTIK_SECRET_KEY FLASK_SECRET_KEY; do
  sed -i "s|^$name=.*|$name=$(openssl rand -hex 32)|" .env
done
grep CHANGE_ME .env
```

The last command should list only `OIDC_CLIENT_ID` and `OIDC_CLIENT_SECRET`. You fill those in at step 5. (Either OS can also use `python -c "import secrets; print(secrets.token_hex(32))"` to make a secret.)

### 3. Start Authentik

```
docker compose up -d
docker compose ps
```

The first start downloads the images and sets up the database. Wait 1 to 2 minutes until `server` and `worker` show as running/healthy. If something looks wrong, check `docker compose logs -f server worker`.

This uses `docker-compose.yml`: Authentik `ghcr.io/goauthentik/server:2026.8.7`, Postgres `16.10-alpine`, ports `127.0.0.1:9000` (HTTP) and `127.0.0.1:9443` (HTTPS). The brief mentioned Redis, but this Authentik version no longer uses it, so there is no Redis service. To check the ports are local-only (PR evidence): `docker compose config` and look for `host_ip: 127.0.0.1` under `ports`.

> Options: if port 9000 is taken, change the left side of the port mapping in `docker-compose.yml` (for example `"127.0.0.1:9001:9000"`) and use that port in every URL below and in `OIDC_METADATA_URL`.

### 4. Create the Authentik admin

Open http://localhost:9000/if/flow/initial-setup/ (keep the trailing slash). Enter an email and a password for the default admin account, **akadmin**, and continue. You are now signed in to Authentik. Click **Admin interface** (top right) to open the admin screens.

### 5. Create the OIDC provider and application

In the Authentik admin interface:

1. **Applications > Applications > Create with Provider**.
2. Application: **Name** `Test Factory`, **Slug** `test-factory`. Click **Next**.
3. Provider type: **OAuth2/OpenID Provider**. Click **Next**.
4. Provider settings:
   - **Authorization flow**: `default-provider-authorization-implicit-consent` (no extra "allow" screen) or `...-explicit-consent` (shows one). Either works.
   - **Client type**: `Confidential`.
   - **Client ID** and **Client Secret**: copy both now (you can also find them later under Applications > Providers).
   - **Redirect URIs/Origins**: matching mode **Strict**, URL `http://localhost:8000/callback`.
   - **Signing Key**: `authentik Self-signed Certificate`.
   - Under **Advanced protocol settings**, make sure **Scopes** include `openid`, `email` and `profile` (they are selected by default).
5. Click **Next** through **Configure Bindings** (leave empty so any Authentik user can sign in), then **Submit**.

Put the two values into `.env` (open it with `notepad .env` on Windows or `nano .env` on Linux):

```
OIDC_CLIENT_ID=<the Client ID>
OIDC_CLIENT_SECRET=<the Client Secret>
```

`OIDC_METADATA_URL` is already set for the slug `test-factory`. You can open it in a browser to check: http://localhost:9000/application/o/test-factory/.well-known/openid-configuration

### 6. Create the test user

Per D-028: you (akadmin) plus one test user.

1. **Directory > Users > Create**. Fill in **Username** (for example `testuser`), **Name** and **Email** (the app shows name and email), leave the type as **Internal**, click **Create**.
2. Click the new user, then **Set password**, enter a password, and save.

Optional: give akadmin your real name under Directory > Users > akadmin > Edit, so the app shows it.

### 7. Start the web app (one command)

First time only, create a virtual environment and install the app's packages:

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

(If PowerShell blocks `Activate.ps1`, run `Set-ExecutionPolicy -Scope Process Bypass` first.)

Linux (bash):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Then start the app (it reads `.env` by itself):

- Windows (PowerShell): `$env:PYTHONPATH="src"; python -m login_app`
- Linux (bash): `PYTHONPATH=src python -m login_app`

Open **http://localhost:8000/** (use `localhost`, not `127.0.0.1`, so it matches the redirect URI). You are sent to the Authentik sign-in page; after signing in you see your name, email and a **Sign out** button. Stop the app with Ctrl+C.

> Options: to use another port, set `APP_PORT` and `OIDC_REDIRECT_URI` in `.env` (for example `APP_PORT=8001` and `OIDC_REDIRECT_URI=http://localhost:8001/callback`) and change the redirect URI in the Authentik provider to match. Values already set in your shell win over `.env`.

### What "Sign out" does

The **Sign out** button sends a POST to `/logout`. (A plain GET to http://localhost:8000/logout does the same thing, which is handy for testing.) The app always clears its own session first. Then:

- **Authentik offers an `end_session_endpoint`** (it normally does): the app sends you to Authentik's end-session page, which ends your Authentik session too and shows a "logged out" page. Opening http://localhost:8000/ again takes you to the Authentik sign-in page.
- **No `end_session_endpoint`**: the app sends you to `/`, which sends you on to `/login` and Authentik. Because you are still signed in to Authentik itself, Authentik may sign you straight back in without asking for a password. That is normal single sign-on behavior, not a bug. To get the password prompt, also sign out of Authentik at http://localhost:9000/ or use a private browser window.

### Manual checks for Gate 3

- **B2**: sign in as akadmin, then as the test user (private window or after signing out). Each time the page shows that user's name and email and a **Sign out** button.
- **B4**: on the Authentik sign-in page, enter the test user with a wrong password. Authentik shows an error and you stay on its sign-in page; http://localhost:8000/ is never shown.
- Also confirm B3 by hand: click **Sign out**, then open http://localhost:8000/ and you are sent back to sign-in.

### Stop or reset

```
docker compose down       # stop Authentik, keep its data (users, provider)
docker compose down -v    # stop AND wipe the database volume (start again from step 4)
```

`down -v` deletes the Postgres volume. The local `data/`, `certs/` and `custom-templates/` folders (git-ignored) stay; delete them by hand for a completely fresh start.

### Options for later (D-021)

- **Where Authentik runs**: here it runs locally in Docker. Later it could run on a cloud server or home server; the app would only change `OIDC_METADATA_URL`, the client ID/secret and the redirect URI (HTTPS required). Not done in this test.
- **Which login provider**: the app speaks standard OIDC, so a hosted identity provider can replace Authentik. **Microsoft Entra** is planned for the next brief (D-025).
- **Ports**: Authentik's ports are set in `docker-compose.yml`; the app's port is `APP_PORT` (see step 7).

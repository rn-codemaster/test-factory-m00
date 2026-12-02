"""Start the login test app: PYTHONPATH=src python -m login_app

Reads ./.env (the same file Docker Compose uses) if it exists. Values that
are already set in the environment win over the file.
"""

import os
import sys
from pathlib import Path

from login_app import create_app


def load_dotenv(path=".env"):
    """Tiny .env reader: KEY=VALUE lines, # comments, optional quotes."""
    file = Path(path)
    if not file.is_file():
        return
    for line in file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        os.environ.setdefault(key, value)


def main():
    load_dotenv()
    port = int(os.environ.get("APP_PORT", "8000"))
    try:
        app = create_app()
    except RuntimeError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    print(f"Open http://localhost:{port}/  (Ctrl+C to stop)")
    app.run(host="127.0.0.1", port=port, load_dotenv=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())

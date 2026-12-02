"""docker-compose.yml guard rails: local-only ports, pinned images, no Docker
socket. (Plain text checks; CI has no Docker.)"""

import re
from pathlib import Path

COMPOSE = (Path(__file__).resolve().parents[1] / "docker-compose.yml").read_text(
    encoding="utf-8"
)
LINES = [line for line in COMPOSE.splitlines() if not line.strip().startswith("#")]


def published_ports():
    ports, indent = [], None
    for line in LINES:
        stripped = line.strip()
        current = len(line) - len(line.lstrip())
        if stripped == "ports:":
            indent = current
            continue
        if indent is not None:
            if stripped.startswith("-") and current > indent:
                ports.append(stripped.lstrip("- ").strip("\"'"))
            elif stripped:
                indent = None
    return ports


def test_every_published_port_is_bound_to_localhost():
    ports = published_ports()
    assert ports == ["127.0.0.1:9000:9000", "127.0.0.1:9443:9443"]


def test_images_are_pinned():
    images = re.findall(r"^\s*image:\s*(\S+)", "\n".join(LINES), re.MULTILINE)
    assert sorted(images) == sorted([
        "docker.io/library/postgres:16.10-alpine",
        "ghcr.io/goauthentik/server:2026.8.7",
        "ghcr.io/goauthentik/server:2026.8.7",
    ])


def test_docker_socket_is_not_mounted():
    assert not any("docker.sock" in line for line in LINES)


def test_secrets_come_from_env_with_required_check():
    assert "${PG_PASS:?" in COMPOSE
    assert "${AUTHENTIK_SECRET_KEY:?" in COMPOSE

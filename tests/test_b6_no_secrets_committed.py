"""B6: no passwords, client secrets or keys in the repo; only .env.example
with placeholders; .env is git-ignored. Scans tracked files plus untracked
files that are not ignored (what `git add -A` would pick up)."""

import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

PLACEHOLDER = "CHANGE_ME"

SECRET_PATTERNS = [
    ("GitHub token", re.compile(r"\bghp_[A-Za-z0-9]{30,}")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]

# name = value / name: value, where name looks secret and value is long.
ASSIGNMENT = re.compile(
    r"(?i)([A-Za-z0-9_.-]*(?:password|passwd|pass|secret|token|api_?key|private_?key)"
    r"[A-Za-z0-9_.-]*)[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9+/_=\-]{16,})"
)


def git(*args):
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True, check=False
    )


def repo_files():
    tracked = git("ls-files", "-z")
    untracked = git("ls-files", "-z", "--others", "--exclude-standard")
    assert tracked.returncode == 0, tracked.stderr
    assert untracked.returncode == 0, untracked.stderr
    names = set(filter(None, tracked.stdout.split("\0") + untracked.stdout.split("\0")))
    return sorted(REPO / n for n in names if (REPO / n).is_file())


def find_secrets(text):
    hits = []
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            hits.append(label)
    for match in ASSIGNMENT.finditer(text):
        value = match.group(2)
        if PLACEHOLDER in value.upper():
            continue
        hits.append(f"assignment to {match.group(1)}")
    return hits


def test_b6_scanner_catches_known_secret_shapes():
    # Built at runtime so this file never contains a secret-looking literal.
    samples = [
        "gh" + "p_" + "A1" * 18,
        "github" + "_pat_" + "B2" * 15,
        "-----BEGIN " + "RSA PRIVATE KEY-----",
        "PG_" + "PASS=" + "9f8e7d6c5b4a" * 3,
        "client_" + 'secret: "' + "s3cr3tV4lu3" * 2 + '"',
    ]
    for sample in samples:
        assert find_secrets(sample), sample
    assert not find_secrets("PG_PASS=" + PLACEHOLDER)
    assert not find_secrets("AUTHENTIK_SECRET_KEY: ${AUTHENTIK_SECRET_KEY:?required}")


def test_b6_no_secret_looking_values_in_repo_files():
    files = repo_files()
    assert files, "git ls-files returned nothing"
    problems = []
    for path in files:
        if path.stat().st_size > 1_000_000:
            continue
        text = path.read_bytes().decode("utf-8", errors="ignore")
        for hit in find_secrets(text):
            problems.append(f"{path.relative_to(REPO)}: {hit}")
    assert not problems, "Possible secrets found:\n" + "\n".join(problems)


def test_b6_dotenv_is_git_ignored():
    result = git("check-ignore", "-q", ".env")
    assert result.returncode == 0, ".env must be listed in .gitignore"
    assert ".env" not in git("ls-files").stdout.split()


def test_b6_env_example_is_tracked_not_ignored():
    assert git("check-ignore", "-q", ".env.example").returncode == 1


def test_b6_env_example_has_only_placeholders():
    secret_name = re.compile(r"PASS|SECRET|KEY", re.IGNORECASE)
    allowed_plain = {
        "PG_USER": "authentik",
        "PG_DB": "authentik",
        "OIDC_METADATA_URL": (
            "http://localhost:9000/application/o/test-factory/.well-known/openid-configuration"
        ),
    }
    seen = {}
    for line in (REPO / ".env.example").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, value = line.split("=", 1)
        seen[name] = value
        if secret_name.search(name) or name == "OIDC_CLIENT_ID":
            assert value == PLACEHOLDER, f"{name} must be {PLACEHOLDER}"
        else:
            assert allowed_plain.get(name) == value, f"unexpected value for {name}"

    for name in ("PG_PASS", "AUTHENTIK_SECRET_KEY", "FLASK_SECRET_KEY",
                 "OIDC_CLIENT_ID", "OIDC_CLIENT_SECRET", "OIDC_METADATA_URL",
                 "PG_USER", "PG_DB"):
        assert name in seen, f".env.example is missing {name}"


@pytest.mark.parametrize("name", ["data/", "certs/", "custom-templates/"])
def test_b6_authentik_local_folders_are_ignored(name):
    assert git("check-ignore", "-q", name + "x").returncode == 0

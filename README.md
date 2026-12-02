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

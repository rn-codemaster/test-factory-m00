"""Board-feet calculator (M-00 TEST dry run).

Command line, from the repo root:

    PYTHONPATH=src python -m board_feet 2 6 12
    PYTHONPATH=src python -m board_feet 2 6 12 10    # optional qty
"""

import sys


def board_feet(thickness_in, width_in, length_ft, qty=1):
    """Return board feet as a float: thickness_in * width_in * length_ft / 12 * qty.

    Raises ValueError if thickness_in, width_in, length_ft, or qty is zero
    or negative. qty is treated like a dimension for this check.
    """
    for name, value in (
        ("thickness_in", thickness_in),
        ("width_in", width_in),
        ("length_ft", length_ft),
        ("qty", qty),
    ):
        if value <= 0:
            raise ValueError(f"{name} must be greater than 0, got {value}")
    return float(thickness_in * width_in * length_ft / 12 * qty)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) not in (3, 4):
        print("usage: python -m board_feet THICKNESS_IN WIDTH_IN LENGTH_FT [QTY]", file=sys.stderr)
        return 2
    try:
        numbers = [float(a) for a in args]
        print(board_feet(*numbers))
    except ValueError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

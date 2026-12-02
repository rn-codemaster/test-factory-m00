## What this PR does

<!-- One or two sentences. Link the brief, e.g. docs/briefs/M-00.md -->

## Case-to-test table

| Case | Behavior | Test / evidence |
|------|----------|-----------------|
| B1 | `board_feet(2, 6, 12)` returns 12.0 | `tests/test_board_feet.py::test_b1_single_2x6x12_board_is_12_board_feet` |
| B2 | `board_feet(2, 6, 12, qty=10)` returns 120.0 | `tests/test_board_feet.py::test_b2_qty_10_of_2x6x12_is_120_board_feet` |
| B3 | Zero or negative dimension (and qty) raises ValueError naming the argument | `tests/test_board_feet.py::test_b3_zero_or_negative_dimension_raises_value_error` |
| B4 | Failing PR is blocked from merging into main | TODO: link to throwaway failing PR (closed, not merged) + branch-protection API output/screenshot |

## Evidence

- Green CI run: <!-- link -->
- Branch protection on main: <!-- screenshot or API output -->
- Blocked throwaway PR (B4): <!-- link -->

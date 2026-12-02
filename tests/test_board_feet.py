import pytest

from board_feet import board_feet


def test_b1_single_2x6x12_board_is_12_board_feet():
    result = board_feet(2, 6, 12)
    assert result == 12.0
    assert isinstance(result, float)


def test_b2_qty_10_of_2x6x12_is_120_board_feet():
    assert board_feet(2, 6, 12, qty=10) == 120.0


# B3: qty is treated as a dimension, so qty <= 0 also raises ValueError.
@pytest.mark.parametrize("bad_value", [0, -1])
@pytest.mark.parametrize("arg_name", ["thickness_in", "width_in", "length_ft", "qty"])
def test_b3_zero_or_negative_dimension_raises_value_error(arg_name, bad_value):
    kwargs = {"thickness_in": 2, "width_in": 6, "length_ft": 12, "qty": 1}
    kwargs[arg_name] = bad_value
    with pytest.raises(ValueError, match=arg_name):
        board_feet(**kwargs)

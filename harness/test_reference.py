"""Sanity checks on the committed reference digits of pi."""
import os

REF_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "reference", "pi_100001.txt",
)


def load_reference():
    with open(REF_PATH) as f:
        return f.read().strip()


def test_reference_length():
    assert len(load_reference()) == 100_001  # "3" + 100,000 decimals


def test_reference_known_50_digit_prefix():
    # Digit index 49 is the witness for the remainder-array off-by-one bug.
    assert load_reference().startswith(
        "31415926535897932384626433832795028841971693993751"
    )


def test_reference_is_all_digits():
    assert load_reference().isdigit()

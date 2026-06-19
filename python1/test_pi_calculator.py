import os

from pi_calculator import calculate_pi_digits

REF_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "reference", "pi_100001.txt",
)

with open(REF_PATH) as f:
    REFERENCE = f.read().strip()


def as_string(digit_list):
    return "".join(str(d) for d in digit_list)


def test_first_digit_is_3():
    assert as_string(calculate_pi_digits(1)) == "3"


def test_first_10_digits():
    assert as_string(calculate_pi_digits(10)) == "3141592653"


def test_first_50_digits_off_by_one_regression():
    # The old remainder array of size 10n/3 (no +1) got digit 50 wrong.
    assert as_string(calculate_pi_digits(50)) == (
        "31415926535897932384626433832795028841971693993751")


def test_first_100_digits():
    assert as_string(calculate_pi_digits(100)) == REFERENCE[:100]


def test_first_1000_digits_match_reference():
    assert as_string(calculate_pi_digits(1000)) == REFERENCE[:1000]


def test_checksum_1000():
    assert sum(calculate_pi_digits(1000)) == sum(
        int(c) for c in REFERENCE[:1000])

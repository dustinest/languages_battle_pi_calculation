"""Generate reference digits of pi with two independent Machin-like formulas.

Pure integer arithmetic, no dependencies. The two formulas must agree on
every digit or the script aborts, so a bug in one cannot slip through.
Writes "3" + 100,000 decimals (100,001 chars) + newline to pi_100001.txt.
Takes a few minutes in CPython.
"""
import os
import sys

# Python 3.12+ limits integer→string conversions by default; lift that cap.
sys.set_int_max_str_digits(0)

N_DECIMALS = 100_000
GUARD = 25  # extra decimals computed to absorb truncation error


def arctan_inv(x, scale):
    """arctan(1/x) * scale using the Taylor series, integer arithmetic."""
    total = term = scale // x
    x_squared = x * x
    k = 3
    while term:
        term //= x_squared
        if (k // 2) % 2 == 1:
            total -= term // k
        else:
            total += term // k
        k += 2
    return total


def pi_digits(n_decimals):
    scale = 10 ** (n_decimals + GUARD)
    # Machin (1706): pi/4 = 4*arctan(1/5) - arctan(1/239)
    machin = 4 * (4 * arctan_inv(5, scale) - arctan_inv(239, scale))
    # Hutton (1776): pi/4 = 2*arctan(1/3) + arctan(1/7)
    hutton = 4 * (2 * arctan_inv(3, scale) + arctan_inv(7, scale))
    machin_digits = str(machin)[: n_decimals + 1]
    hutton_digits = str(hutton)[: n_decimals + 1]
    if machin_digits != hutton_digits:
        raise AssertionError("formulas disagree — increase GUARD")
    return machin_digits


def main():
    digits = pi_digits(N_DECIMALS)
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "pi_100001.txt")
    with open(out_path, "w") as f:
        f.write(digits + "\n")
    print("wrote %d digits to %s" % (len(digits), out_path))


if __name__ == "__main__":
    main()

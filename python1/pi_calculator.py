"""Pi digits via the Rabinowitz-Wagon spigot algorithm.
http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml

CLI contract shared by every language in this repo:
    --mode verify --digits N    print the first N digits of pi
    --mode bench [--max-digits M] [--iterations I]
                                print one JSON line of timings per digit size
"""
import sys
import time

DEFAULT_MAX_DIGITS = 100000
DEFAULT_ITERATIONS = 11
USAGE = ("usage: pi_calculator.py [--mode bench|verify] [--digits N] "
         "[--max-digits M] [--iterations I]")


def calculate_pi_digits(digits):
    remainders_length = 10 * digits // 3 + 1
    remainders = [2] * remainders_length
    pi_digits = [0] * digits

    temp_invalid = 0  # digits still provisional: a later carry may bump them
    carry_over = 0
    for i in range(digits):
        for k in range(remainders_length - 1, 0, -1):
            sum_of_carry_over = remainders[k] * 10 + carry_over
            carry_over = sum_of_carry_over // (2 * k + 1) * k
            remainders[k] = sum_of_carry_over % (2 * k + 1)
        sum_of_carry_over = remainders[0] * 10 + carry_over
        next_number = sum_of_carry_over // 10
        remainders[0] = sum_of_carry_over % 10
        if next_number == 9:
            temp_invalid += 1
        elif next_number == 10:
            for h in range(i - temp_invalid, i):
                pi_digits[h] = 0 if pi_digits[h] == 9 else pi_digits[h] + 1
            temp_invalid = 1
            next_number = 0
        else:
            temp_invalid = 1
        pi_digits[i] = next_number
    return pi_digits


def run_benchmark(max_digits, iterations):
    digits = 10
    while digits <= max_digits:
        times = []
        checksum = 0
        for _ in range(iterations):
            start = time.perf_counter_ns()
            result = calculate_pi_digits(digits)
            times.append((time.perf_counter_ns() - start) / 1e6)
            checksum = sum(result)
        times.sort()
        print('{"language":"python","digits":%d,"checksum":%d,'
              '"best_ms":%.3f,"median_ms":%.3f,"worst_ms":%.3f}'
              % (digits, checksum, times[0], times[len(times) // 2],
                 times[-1]), flush=True)
        digits *= 10


def _usage():
    print(USAGE, file=sys.stderr)
    return 2


def main(argv):
    mode = "bench"
    digits = -1
    max_digits = DEFAULT_MAX_DIGITS
    iterations = DEFAULT_ITERATIONS
    i = 0
    while i < len(argv):
        if i + 1 >= len(argv):
            return _usage()
        flag, value = argv[i], argv[i + 1]
        if flag == "--mode":
            if value not in ("bench", "verify"):
                return _usage()
            mode = value
        elif flag in ("--digits", "--max-digits", "--iterations"):
            if not value.isdigit() or int(value) < 1:
                return _usage()
            if flag == "--digits":
                digits = int(value)
            elif flag == "--max-digits":
                max_digits = int(value)
            else:
                iterations = int(value)
        else:
            return _usage()
        i += 2
    if mode == "verify":
        if digits < 1:
            return _usage()
        print("".join(str(d) for d in calculate_pi_digits(digits)))
        return 0
    run_benchmark(max_digits, iterations)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

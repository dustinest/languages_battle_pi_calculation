<?php
// Pi digits via the Rabinowitz-Wagon spigot algorithm.
// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
//
// CLI contract shared by every language in this repo:
//   --mode verify --digits N    print the first N digits of pi
//   --mode bench [--max-digits M] [--iterations I]
//                               print one JSON line of timings per digit size

const DEFAULT_MAX_DIGITS = 100000;
const DEFAULT_ITERATIONS = 11;
const USAGE = "usage: php pi_calculator.php [--mode bench|verify] [--digits N] [--max-digits M] [--iterations I]\n";

function calculatePiDigits(int $digits): array {
    $remaindersLength = intdiv(10 * $digits, 3) + 1;
    $remainders = array_fill(0, $remaindersLength, 2);
    $piDigits = array_fill(0, $digits, 0);

    $tempInvalid = 0; // digits still provisional: a later carry may bump them
    $carryOver = 0;
    for ($i = 0; $i < $digits; $i++) {
        for ($k = $remaindersLength - 1; $k > 0; $k--) {
            $sumOfCarryOver = $remainders[$k] * 10 + $carryOver;
            $carryOver = intdiv($sumOfCarryOver, 2 * $k + 1) * $k;
            $remainders[$k] = $sumOfCarryOver % (2 * $k + 1);
        }
        $sumOfCarryOver = $remainders[0] * 10 + $carryOver;
        $nextNumber = intdiv($sumOfCarryOver, 10);
        $remainders[0] = $sumOfCarryOver % 10;
        if ($nextNumber === 9) {
            $tempInvalid++;
        } elseif ($nextNumber === 10) {
            for ($h = $i - $tempInvalid; $h < $i; $h++) {
                $piDigits[$h] = $piDigits[$h] === 9 ? 0 : $piDigits[$h] + 1;
            }
            $tempInvalid = 1;
            $nextNumber = 0;
        } else {
            $tempInvalid = 1;
        }
        $piDigits[$i] = $nextNumber;
    }
    return $piDigits;
}

function runBenchmark(int $maxDigits, int $iterations): void {
    for ($digits = 10; $digits <= $maxDigits; $digits *= 10) {
        $times = [];
        $checksum = 0;
        for ($i = 0; $i < $iterations; $i++) {
            $start = hrtime(true);
            $result = calculatePiDigits($digits);
            $times[] = (hrtime(true) - $start) / 1e6;
            $checksum = array_sum($result);
        }
        sort($times); // sort(), not asort(): we want re-indexed sorted values
        // %.3F (capital F) is locale-independent
        printf('{"language":"php","digits":%d,"checksum":%d,"best_ms":%.3F,"median_ms":%.3F,"worst_ms":%.3F}' . "\n",
            $digits, $checksum, $times[0],
            $times[intdiv(count($times), 2)], $times[count($times) - 1]);
    }
}

function usage(): int {
    fwrite(STDERR, USAGE);
    return 2;
}

function piCalculatorMain(array $args): int {
    $mode = 'bench';
    $digits = -1;
    $maxDigits = DEFAULT_MAX_DIGITS;
    $iterations = DEFAULT_ITERATIONS;
    for ($i = 0; $i < count($args); $i += 2) {
        if (!isset($args[$i + 1])) {
            return usage();
        }
        $flag = $args[$i];
        $value = $args[$i + 1];
        if ($flag === '--mode') {
            if ($value !== 'bench' && $value !== 'verify') {
                return usage();
            }
            $mode = $value;
        } elseif (in_array($flag, ['--digits', '--max-digits', '--iterations'], true)) {
            if (!ctype_digit($value) || (int)$value < 1) {
                return usage();
            }
            if ($flag === '--digits') {
                $digits = (int)$value;
            } elseif ($flag === '--max-digits') {
                $maxDigits = (int)$value;
            } else {
                $iterations = (int)$value;
            }
        } else {
            return usage();
        }
    }
    if ($mode === 'verify') {
        if ($digits < 1) {
            return usage();
        }
        echo implode('', calculatePiDigits($digits)) . "\n";
        return 0;
    }
    runBenchmark($maxDigits, $iterations);
    return 0;
}

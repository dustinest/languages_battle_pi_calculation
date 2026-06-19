<?php
require __DIR__ . '/pi_functions.php';

$failures = 0;

function check(string $name, $actual, $expected): void {
    global $failures;
    if ($actual === $expected) {
        echo "ok - $name\n";
    } else {
        $failures++;
        echo "FAIL - $name\n  expected: " . var_export($expected, true)
            . "\n  actual:   " . var_export($actual, true) . "\n";
    }
}

$reference = trim(file_get_contents(__DIR__ . '/../reference/pi_100001.txt'));

check('first digit', implode('', calculatePiDigits(1)), '3');
check('first 10 digits', implode('', calculatePiDigits(10)), '3141592653');
check('first 50 digits (off-by-one regression)',
    implode('', calculatePiDigits(50)),
    '31415926535897932384626433832795028841971693993751');
check('first 100 digits', implode('', calculatePiDigits(100)),
    substr($reference, 0, 100));
check('first 1000 digits', implode('', calculatePiDigits(1000)),
    substr($reference, 0, 1000));
check('checksum 1000', array_sum(calculatePiDigits(1000)),
    array_sum(array_map('intval', str_split(substr($reference, 0, 1000)))));

exit($failures === 0 ? 0 : 1);

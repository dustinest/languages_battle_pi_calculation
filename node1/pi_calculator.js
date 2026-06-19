// Pi digits via the Rabinowitz-Wagon spigot algorithm.
// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
//
// CLI contract shared by every language in this repo:
//   --mode verify --digits N    print the first N digits of pi
//   --mode bench [--max-digits M] [--iterations I]
//                               print one JSON line of timings per digit size
'use strict';

const DEFAULT_MAX_DIGITS = 100000;
const DEFAULT_ITERATIONS = 11;
const USAGE = 'usage: node pi_calculator.js [--mode bench|verify] ' +
    '[--digits N] [--max-digits M] [--iterations I]';

function calculatePiDigits(digits) {
    const remaindersLength = Math.floor(10 * digits / 3) + 1;
    const remainders = new Array(remaindersLength).fill(2);
    const piDigits = new Array(digits).fill(0);

    let tempInvalid = 0; // digits still provisional: a later carry may bump them
    let carryOver = 0;
    for (let i = 0; i < digits; i++) {
        for (let k = remaindersLength - 1; k > 0; k--) {
            const sumOfCarryOver = remainders[k] * 10 + carryOver;
            carryOver = Math.floor(sumOfCarryOver / (2 * k + 1)) * k;
            remainders[k] = sumOfCarryOver % (2 * k + 1);
        }
        const sumOfCarryOver = remainders[0] * 10 + carryOver;
        let nextNumber = Math.floor(sumOfCarryOver / 10);
        remainders[0] = sumOfCarryOver % 10;
        if (nextNumber === 9) {
            tempInvalid++;
        } else if (nextNumber === 10) {
            for (let h = i - tempInvalid; h < i; h++) {
                piDigits[h] = piDigits[h] === 9 ? 0 : piDigits[h] + 1;
            }
            tempInvalid = 1;
            nextNumber = 0;
        } else {
            tempInvalid = 1;
        }
        piDigits[i] = nextNumber;
    }
    return piDigits;
}

function runBenchmark(maxDigits, iterations) {
    for (let digits = 10; digits <= maxDigits; digits *= 10) {
        const times = [];
        let checksum = 0;
        for (let i = 0; i < iterations; i++) {
            const start = process.hrtime.bigint();
            const result = calculatePiDigits(digits);
            times.push(Number(process.hrtime.bigint() - start) / 1e6);
            checksum = result.reduce((sum, d) => sum + d, 0);
        }
        times.sort((a, b) => a - b);
        console.log(`{"language":"node","digits":${digits},` +
            `"checksum":${checksum},"best_ms":${times[0].toFixed(3)},` +
            `"median_ms":${times[Math.floor(times.length / 2)].toFixed(3)},` +
            `"worst_ms":${times[times.length - 1].toFixed(3)}}`);
    }
}

function usage() {
    console.error(USAGE);
    return 2;
}

function main(argv) {
    let mode = 'bench';
    let digits = -1;
    let maxDigits = DEFAULT_MAX_DIGITS;
    let iterations = DEFAULT_ITERATIONS;
    for (let i = 0; i < argv.length; i += 2) {
        const flag = argv[i];
        const value = argv[i + 1];
        if (value === undefined) return usage();
        if (flag === '--mode') {
            if (value !== 'bench' && value !== 'verify') return usage();
            mode = value;
        } else if (flag === '--digits' || flag === '--max-digits' ||
                   flag === '--iterations') {
            const n = Number(value);
            if (!Number.isInteger(n) || n < 1) return usage();
            if (flag === '--digits') digits = n;
            else if (flag === '--max-digits') maxDigits = n;
            else iterations = n;
        } else {
            return usage();
        }
    }
    if (mode === 'verify') {
        if (digits < 1) return usage();
        console.log(calculatePiDigits(digits).join(''));
        return 0;
    }
    runBenchmark(maxDigits, iterations);
    return 0;
}

module.exports = { calculatePiDigits };

if (require.main === module) {
    process.exit(main(process.argv.slice(2)));
}

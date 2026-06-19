const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');

const { calculatePiDigits } = require('./pi_calculator.js');

const REFERENCE = fs.readFileSync(
    path.join(__dirname, '..', 'reference', 'pi_100001.txt'), 'utf8').trim();

const asString = (digits) => digits.join('');

test('first digit is 3', () => {
    assert.strictEqual(asString(calculatePiDigits(1)), '3');
});

test('first 10 digits', () => {
    assert.strictEqual(asString(calculatePiDigits(10)), '3141592653');
});

test('first 50 digits (off-by-one regression)', () => {
    assert.strictEqual(asString(calculatePiDigits(50)),
        '31415926535897932384626433832795028841971693993751');
});

test('first 100 digits', () => {
    assert.strictEqual(asString(calculatePiDigits(100)), REFERENCE.slice(0, 100));
});

test('first 1000 digits match reference', () => {
    assert.strictEqual(asString(calculatePiDigits(1000)), REFERENCE.slice(0, 1000));
});

test('checksum of first 1000 digits', () => {
    const expected = REFERENCE.slice(0, 1000).split('')
        .reduce((sum, c) => sum + Number(c), 0);
    assert.strictEqual(
        calculatePiDigits(1000).reduce((sum, d) => sum + d, 0), expected);
});

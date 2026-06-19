#include "pi_algorithm.h"

std::vector<int> calculatePiDigits(int digits) {
	const int remaindersLength = 10 * digits / 3 + 1;
	std::vector<int> remainders(remaindersLength, 2);
	std::vector<int> piDigits(digits, 0);

	int tempInvalid = 0;  // digits still provisional: a later carry may bump them
	int carryOver = 0;
	for (int i = 0; i < digits; i++) {
		for (int k = remaindersLength - 1; k > 0; k--) {
			const int sumOfCarryOver = remainders[k] * 10 + carryOver;
			carryOver = sumOfCarryOver / (2 * k + 1) * k;
			remainders[k] = sumOfCarryOver % (2 * k + 1);
		}
		const int sumOfCarryOver = remainders[0] * 10 + carryOver;
		int nextNumber = sumOfCarryOver / 10;
		remainders[0] = sumOfCarryOver % 10;
		if (nextNumber == 9) {
			tempInvalid++;
		} else if (nextNumber == 10) {
			for (int h = i - tempInvalid; h < i; h++) {
				piDigits[h] = piDigits[h] == 9 ? 0 : piDigits[h] + 1;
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

// Plain-assert tests; built in Release too, so keep assert() alive:
#undef NDEBUG
#include "pi_algorithm.h"

#include <cassert>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

static std::string asString(const std::vector<int>& digits) {
	std::string out;
	out.reserve(digits.size());
	for (int d : digits) out.push_back(static_cast<char>('0' + d));
	return out;
}

static std::string loadReference() {
	// ctest runs this with WORKING_DIRECTORY = cplusplus_1/ (see CMakeLists).
	std::ifstream file("../reference/pi_100001.txt");
	assert(file.good() && "reference file not found - run via ctest");
	std::string digits;
	file >> digits;
	return digits;
}

int main() {
	const std::string reference = loadReference();

	assert(asString(calculatePiDigits(1)) == "3");
	assert(asString(calculatePiDigits(10)) == "3141592653");
	// The old remainder array of size 10n/3 (no +1) got digit 50 wrong.
	assert(asString(calculatePiDigits(50)) ==
	       "31415926535897932384626433832795028841971693993751");
	assert(asString(calculatePiDigits(100)) == reference.substr(0, 100));
	assert(asString(calculatePiDigits(1000)) == reference.substr(0, 1000));

	long long expectedChecksum = 0;
	for (int i = 0; i < 1000; i++) expectedChecksum += reference[i] - '0';
	long long actualChecksum = 0;
	for (int d : calculatePiDigits(1000)) actualChecksum += d;
	assert(actualChecksum == expectedChecksum);

	std::cout << "all pi_algorithm tests passed" << std::endl;
	return 0;
}

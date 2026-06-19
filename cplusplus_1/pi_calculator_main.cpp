// CLI contract shared by every language in this repo:
//   --mode verify --digits N    print the first N digits of pi
//   --mode bench [--max-digits M] [--iterations I]
//                               print one JSON line of timings per digit size
#include "pi_algorithm.h"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

namespace {

constexpr int kDefaultMaxDigits = 100000;
constexpr int kDefaultIterations = 11;
const char* kUsage =
    "usage: pi_calculator [--mode bench|verify] [--digits N] "
    "[--max-digits M] [--iterations I]";

long long checksum(const std::vector<int>& digits) {
	long long sum = 0;
	for (int d : digits) sum += d;
	return sum;
}

void runBenchmark(int maxDigits, int iterations) {
	for (int digits = 10; digits <= maxDigits; digits *= 10) {
		std::vector<double> times;
		times.reserve(iterations);
		long long sum = 0;
		for (int i = 0; i < iterations; i++) {
			const auto start = std::chrono::steady_clock::now();
			const std::vector<int> result = calculatePiDigits(digits);
			const std::chrono::duration<double, std::milli> elapsed =
			    std::chrono::steady_clock::now() - start;
			times.push_back(elapsed.count());
			sum = checksum(result);
		}
		std::sort(times.begin(), times.end());
		std::printf(
		    "{\"language\":\"cpp\",\"digits\":%d,\"checksum\":%lld,"
		    "\"best_ms\":%.3f,\"median_ms\":%.3f,\"worst_ms\":%.3f}\n",
		    digits, sum, times.front(), times[times.size() / 2], times.back());
	}
}

int usage() {
	std::cerr << kUsage << std::endl;
	return 2;
}

bool parsePositive(const char* text, int& out) {
	char* end = nullptr;
	const long value = std::strtol(text, &end, 10);
	if (end == text || *end != '\0' || value < 1 || value > 1000000000L) {
		return false;
	}
	out = static_cast<int>(value);
	return true;
}

}  // namespace

int main(int argc, char** argv) {
	std::string mode = "bench";
	int digitsArg = -1;
	int maxDigits = kDefaultMaxDigits;
	int iterations = kDefaultIterations;
	for (int i = 1; i < argc; i += 2) {
		if (i + 1 >= argc) return usage();
		const std::string flag = argv[i];
		const char* value = argv[i + 1];
		if (flag == "--mode") {
			mode = value;
			if (mode != "bench" && mode != "verify") return usage();
		} else if (flag == "--digits") {
			if (!parsePositive(value, digitsArg)) return usage();
		} else if (flag == "--max-digits") {
			if (!parsePositive(value, maxDigits)) return usage();
		} else if (flag == "--iterations") {
			if (!parsePositive(value, iterations)) return usage();
		} else {
			return usage();
		}
	}
	if (mode == "verify") {
		if (digitsArg < 1) return usage();
		std::string out;
		for (int d : calculatePiDigits(digitsArg)) {
			out.push_back(static_cast<char>('0' + d));
		}
		std::cout << out << std::endl;
		return 0;
	}
	runBenchmark(maxDigits, iterations);
	return 0;
}

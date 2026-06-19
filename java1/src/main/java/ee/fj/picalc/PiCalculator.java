package ee.fj.picalc;

import java.util.Arrays;
import java.util.Locale;

/**
 * Pi digits via the Rabinowitz-Wagon spigot algorithm.
 * http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
 *
 * CLI contract shared by every language in this repo:
 *   --mode verify --digits N    print the first N digits of pi
 *   --mode bench [--max-digits M] [--iterations I]
 *                               print one JSON line of timings per digit size
 */
public class PiCalculator {
	static final int DEFAULT_MAX_DIGITS = 100000;
	static final int DEFAULT_ITERATIONS = 11;
	private static final String USAGE =
			"usage: java -jar PiCalculatorJava1-1.0-SNAPSHOT.jar [--mode bench|verify] [--digits N] [--max-digits M] [--iterations I]";

	public static int[] calculatePiDigits(int digits) {
		final int remaindersLength = 10 * digits / 3 + 1;
		final int[] remainders = new int[remaindersLength];
		Arrays.fill(remainders, 2);
		final int[] piDigits = new int[digits];

		int tempInvalid = 0; // digits still provisional: a later carry may bump them
		int carryOver = 0;
		for (int i = 0; i < digits; i++) {
			for (int k = remaindersLength - 1; k > 0; k--) {
				int sumOfCarryOver = remainders[k] * 10 + carryOver;
				carryOver = sumOfCarryOver / (2 * k + 1) * k;
				remainders[k] = sumOfCarryOver % (2 * k + 1);
			}
			int sumOfCarryOver = remainders[0] * 10 + carryOver;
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

	static long checksum(int[] digits) {
		long sum = 0;
		for (int d : digits) sum += d;
		return sum;
	}

	static String asString(int[] digits) {
		StringBuilder builder = new StringBuilder(digits.length);
		for (int d : digits) builder.append(d);
		return builder.toString();
	}

	private static void runBenchmark(int maxDigits, int iterations) {
		for (int digits = 10; digits <= maxDigits; digits *= 10) {
			double[] times = new double[iterations];
			long checksum = 0;
			for (int i = 0; i < iterations; i++) {
				long start = System.nanoTime();
				int[] result = calculatePiDigits(digits);
				times[i] = (System.nanoTime() - start) / 1e6;
				checksum = checksum(result);
			}
			Arrays.sort(times);
			System.out.printf(Locale.ROOT,
					"{\"language\":\"java\",\"digits\":%d,\"checksum\":%d,\"best_ms\":%.3f,\"median_ms\":%.3f,\"worst_ms\":%.3f}%n",
					digits, checksum, times[0], times[times.length / 2],
					times[times.length - 1]);
		}
	}

	private static int usage() {
		System.err.println(USAGE);
		return 2;
	}

	private static int parsePositive(String value) {
		try {
			int n = Integer.parseInt(value);
			return n >= 1 ? n : -1;
		} catch (NumberFormatException e) {
			return -1;
		}
	}

	static int run(String[] args) {
		String mode = "bench";
		int digitsArg = -1;
		int maxDigits = DEFAULT_MAX_DIGITS;
		int iterations = DEFAULT_ITERATIONS;
		for (int i = 0; i < args.length; i += 2) {
			if (i + 1 >= args.length) return usage();
			String flag = args[i];
			String value = args[i + 1];
			switch (flag) {
				case "--mode":
					if (!value.equals("bench") && !value.equals("verify")) return usage();
					mode = value;
					break;
				case "--digits":
					digitsArg = parsePositive(value);
					if (digitsArg < 1) return usage();
					break;
				case "--max-digits":
					maxDigits = parsePositive(value);
					if (maxDigits < 1) return usage();
					break;
				case "--iterations":
					iterations = parsePositive(value);
					if (iterations < 1) return usage();
					break;
				default:
					return usage();
			}
		}
		if (mode.equals("verify")) {
			if (digitsArg < 1) return usage();
			System.out.println(asString(calculatePiDigits(digitsArg)));
			return 0;
		}
		runBenchmark(maxDigits, iterations);
		return 0;
	}

	public static void main(String... args) {
		System.exit(run(args));
	}
}

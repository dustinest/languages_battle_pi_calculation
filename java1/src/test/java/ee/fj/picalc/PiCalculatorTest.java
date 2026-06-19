package ee.fj.picalc;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

class PiCalculatorTest {
	// Gradle runs tests with working directory java1/, so the repo root is one up.
	private static String reference() throws IOException {
		return Files.readString(Path.of("..", "reference", "pi_100001.txt")).trim();
	}

	private static String asString(int[] digits) {
		StringBuilder builder = new StringBuilder(digits.length);
		for (int d : digits) builder.append(d);
		return builder.toString();
	}

	@Test
	void firstDigitIs3() {
		assertEquals("3", asString(PiCalculator.calculatePiDigits(1)));
	}

	@Test
	void first50DigitsOffByOneRegression() {
		// The old remainder array of size 10n/3 (no +1) got digit 50 wrong.
		assertEquals("31415926535897932384626433832795028841971693993751",
				asString(PiCalculator.calculatePiDigits(50)));
	}

	@Test
	void knownPrefixesMatchReference() throws IOException {
		String reference = reference();
		for (int n : new int[] {10, 100, 1000}) {
			assertEquals(reference.substring(0, n),
					asString(PiCalculator.calculatePiDigits(n)), "n=" + n);
		}
	}

	@Test
	void checksum1000() throws IOException {
		String reference = reference();
		long expected = 0;
		for (int i = 0; i < 1000; i++) expected += reference.charAt(i) - '0';
		assertEquals(expected,
				PiCalculator.checksum(PiCalculator.calculatePiDigits(1000)));
	}
}

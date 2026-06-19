using System.IO;
using System.Linq;
using PiCalculation1;
using Xunit;

public class PiCalculatorTests
{
    // Tests execute from PiCalculator.Tests/bin/<config>/net8.0 — repo root is 5 levels up.
    private static string Reference() =>
        File.ReadAllText(Path.Combine("..", "..", "..", "..", "..",
            "reference", "pi_100001.txt")).Trim();

    [Fact]
    public void FirstDigitIs3() =>
        Assert.Equal("3",
            PiCalculator.AsString(PiCalculator.CalculatePiDigits(1)));

    [Fact]
    public void First50DigitsOffByOneRegression() =>
        // The old remainder array of size 10n/3 (no +1) got digit 50 wrong.
        Assert.Equal("31415926535897932384626433832795028841971693993751",
            PiCalculator.AsString(PiCalculator.CalculatePiDigits(50)));

    [Theory]
    [InlineData(10)]
    [InlineData(100)]
    [InlineData(1000)]
    public void KnownPrefixesMatchReference(int n) =>
        Assert.Equal(Reference().Substring(0, n),
            PiCalculator.AsString(PiCalculator.CalculatePiDigits(n)));

    [Fact]
    public void Checksum1000()
    {
        long expected = Reference().Substring(0, 1000).Sum(c => (long)(c - '0'));
        Assert.Equal(expected,
            PiCalculator.Checksum(PiCalculator.CalculatePiDigits(1000)));
    }
}

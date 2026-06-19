using System;
using System.Diagnostics;
using System.Globalization;
using System.Text;

namespace PiCalculation1
{
    /// <summary>
    /// Pi digits via the Rabinowitz-Wagon spigot algorithm.
    /// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
    ///
    /// CLI contract shared by every language in this repo:
    ///   --mode verify --digits N    print the first N digits of pi
    ///   --mode bench [--max-digits M] [--iterations I]
    ///                               print one JSON line of timings per digit size
    /// </summary>
    public class PiCalculator
    {
        private const int DefaultMaxDigits = 100000;
        private const int DefaultIterations = 11;
        private const string Usage =
            "usage: PiCalculator [--mode bench|verify] [--digits N] [--max-digits M] [--iterations I]";

        public static int[] CalculatePiDigits(int digits)
        {
            int remaindersLength = 10 * digits / 3 + 1;
            int[] remainders = new int[remaindersLength];
            Array.Fill(remainders, 2);
            int[] piDigits = new int[digits];

            int tempInvalid = 0; // digits still provisional: a later carry may bump them
            int carryOver = 0;
            for (int i = 0; i < digits; i++)
            {
                for (int k = remaindersLength - 1; k > 0; k--)
                {
                    int sumOfCarryOver = remainders[k] * 10 + carryOver;
                    carryOver = sumOfCarryOver / (2 * k + 1) * k;
                    remainders[k] = sumOfCarryOver % (2 * k + 1);
                }
                int sumZero = remainders[0] * 10 + carryOver;
                int nextNumber = sumZero / 10;
                remainders[0] = sumZero % 10;
                if (nextNumber == 9)
                {
                    tempInvalid++;
                }
                else if (nextNumber == 10)
                {
                    for (int h = i - tempInvalid; h < i; h++)
                    {
                        piDigits[h] = piDigits[h] == 9 ? 0 : piDigits[h] + 1;
                    }
                    tempInvalid = 1;
                    nextNumber = 0;
                }
                else
                {
                    tempInvalid = 1;
                }
                piDigits[i] = nextNumber;
            }
            return piDigits;
        }

        public static long Checksum(int[] digits)
        {
            long sum = 0;
            foreach (int d in digits) sum += d;
            return sum;
        }

        public static string AsString(int[] digits)
        {
            var builder = new StringBuilder(digits.Length);
            foreach (int d in digits) builder.Append((char)('0' + d));
            return builder.ToString();
        }

        private static void RunBenchmark(int maxDigits, int iterations)
        {
            for (int digits = 10; digits <= maxDigits; digits *= 10)
            {
                double[] times = new double[iterations];
                long checksum = 0;
                for (int i = 0; i < iterations; i++)
                {
                    var stopwatch = Stopwatch.StartNew();
                    int[] result = CalculatePiDigits(digits);
                    stopwatch.Stop();
                    times[i] = stopwatch.Elapsed.TotalMilliseconds;
                    checksum = Checksum(result);
                }
                Array.Sort(times);
                Console.WriteLine(string.Format(CultureInfo.InvariantCulture,
                    "{{\"language\":\"csharp\",\"digits\":{0},\"checksum\":{1},\"best_ms\":{2:F3},\"median_ms\":{3:F3},\"worst_ms\":{4:F3}}}",
                    digits, checksum, times[0], times[times.Length / 2],
                    times[times.Length - 1]));
            }
        }

        private static int Fail()
        {
            Console.Error.WriteLine(Usage);
            return 2;
        }

        public static int Main(string[] args)
        {
            string mode = "bench";
            int digitsArg = -1;
            int maxDigits = DefaultMaxDigits;
            int iterations = DefaultIterations;
            for (int i = 0; i < args.Length; i += 2)
            {
                if (i + 1 >= args.Length) return Fail();
                string flag = args[i];
                string value = args[i + 1];
                switch (flag)
                {
                    case "--mode":
                        if (value != "bench" && value != "verify") return Fail();
                        mode = value;
                        break;
                    case "--digits":
                    case "--max-digits":
                    case "--iterations":
                        if (!int.TryParse(value, NumberStyles.None,
                                CultureInfo.InvariantCulture, out int n) || n < 1)
                        {
                            return Fail();
                        }
                        if (flag == "--digits") digitsArg = n;
                        else if (flag == "--max-digits") maxDigits = n;
                        else iterations = n;
                        break;
                    default:
                        return Fail();
                }
            }
            if (mode == "verify")
            {
                if (digitsArg < 1) return Fail();
                Console.WriteLine(AsString(CalculatePiDigits(digitsArg)));
                return 0;
            }
            RunBenchmark(maxDigits, iterations);
            return 0;
        }
    }
}

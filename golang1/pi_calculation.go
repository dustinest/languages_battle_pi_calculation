// Pi digits via the Rabinowitz-Wagon spigot algorithm.
// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
//
// CLI contract shared by every language in this repo:
//   --mode verify --digits N    print the first N digits of pi
//   --mode bench [--max-digits M] [--iterations I]
//                               print one JSON line of timings per digit size
package main

import (
	"fmt"
	"os"
	"sort"
	"strconv"
	"strings"
	"time"
)

const defaultMaxDigits = 100000
const defaultIterations = 11

func calculatePiDigits(digits int) []int {
	remaindersLength := 10*digits/3 + 1
	remainders := make([]int, remaindersLength)
	for i := range remainders {
		remainders[i] = 2
	}
	piDigits := make([]int, digits)

	tempInvalid := 0 // digits still provisional: a later carry may bump them
	carryOver := 0
	for i := 0; i < digits; i++ {
		for k := remaindersLength - 1; k > 0; k-- {
			sumOfCarryOver := remainders[k]*10 + carryOver
			carryOver = sumOfCarryOver / (2*k + 1) * k
			remainders[k] = sumOfCarryOver % (2*k + 1)
		}
		sumOfCarryOver := remainders[0]*10 + carryOver
		nextNumber := sumOfCarryOver / 10
		remainders[0] = sumOfCarryOver % 10
		if nextNumber == 9 {
			tempInvalid++
		} else if nextNumber == 10 {
			for h := i - tempInvalid; h < i; h++ {
				if piDigits[h] == 9 {
					piDigits[h] = 0
				} else {
					piDigits[h]++
				}
			}
			tempInvalid = 1
			nextNumber = 0
		} else {
			tempInvalid = 1
		}
		piDigits[i] = nextNumber
	}
	return piDigits
}

func checksum(digits []int) int {
	sum := 0
	for _, d := range digits {
		sum += d
	}
	return sum
}

func digitsAsString(digits []int) string {
	var builder strings.Builder
	builder.Grow(len(digits))
	for _, d := range digits {
		builder.WriteByte(byte('0' + d))
	}
	return builder.String()
}

func runBenchmark(maxDigits, iterations int) {
	for digits := 10; digits <= maxDigits; digits *= 10 {
		times := make([]float64, iterations)
		sum := 0
		for i := 0; i < iterations; i++ {
			start := time.Now()
			result := calculatePiDigits(digits)
			times[i] = float64(time.Since(start).Nanoseconds()) / 1e6
			sum = checksum(result)
		}
		sort.Float64s(times)
		fmt.Printf("{\"language\":\"go\",\"digits\":%d,\"checksum\":%d,\"best_ms\":%.3f,\"median_ms\":%.3f,\"worst_ms\":%.3f}\n",
			digits, sum, times[0], times[len(times)/2], times[len(times)-1])
	}
}

func usage() int {
	fmt.Fprintln(os.Stderr, "usage: pi_calculation [--mode bench|verify] [--digits N] [--max-digits M] [--iterations I]")
	return 2
}

func run(args []string) int {
	mode := "bench"
	digits := -1
	maxDigits := defaultMaxDigits
	iterations := defaultIterations
	for i := 0; i < len(args); i += 2 {
		if i+1 >= len(args) {
			return usage()
		}
		flag, value := args[i], args[i+1]
		switch flag {
		case "--mode":
			if value != "bench" && value != "verify" {
				return usage()
			}
			mode = value
		case "--digits", "--max-digits", "--iterations":
			n, err := strconv.Atoi(value)
			if err != nil || n < 1 {
				return usage()
			}
			switch flag {
			case "--digits":
				digits = n
			case "--max-digits":
				maxDigits = n
			case "--iterations":
				iterations = n
			}
		default:
			return usage()
		}
	}
	if mode == "verify" {
		if digits < 1 {
			return usage()
		}
		fmt.Println(digitsAsString(calculatePiDigits(digits)))
		return 0
	}
	runBenchmark(maxDigits, iterations)
	return 0
}

func main() {
	os.Exit(run(os.Args[1:]))
}

package main

import (
	"os"
	"strings"
	"testing"
)

func loadReference(t *testing.T) string {
	t.Helper()
	data, err := os.ReadFile("../reference/pi_100001.txt")
	if err != nil {
		t.Fatalf("cannot read reference file: %v", err)
	}
	return strings.TrimSpace(string(data))
}

// n=50 is the regression witness for the remainder-array off-by-one.
func TestKnownPrefixes(t *testing.T) {
	reference := loadReference(t)
	for _, n := range []int{1, 10, 50, 100, 1000} {
		got := digitsAsString(calculatePiDigits(n))
		if want := reference[:n]; got != want {
			t.Errorf("calculatePiDigits(%d) = %s, want %s", n, got, want)
		}
	}
}

func TestChecksum1000(t *testing.T) {
	reference := loadReference(t)
	want := 0
	for _, c := range reference[:1000] {
		want += int(c - '0')
	}
	if got := checksum(calculatePiDigits(1000)); got != want {
		t.Errorf("checksum = %d, want %d", got, want)
	}
}

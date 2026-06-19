#pragma once

#include <vector>

// Returns the first `digits` digits of pi (leading 3 included) via the
// Rabinowitz-Wagon spigot algorithm.
// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
std::vector<int> calculatePiDigits(int digits);

cmake_minimum_required(VERSION 3.16)
project(PiCalculator CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
	set(CMAKE_BUILD_TYPE Release)
endif()

add_library(pi_algorithm pi_algorithm.cpp)

add_executable(pi_calculator pi_calculator_main.cpp)
target_link_libraries(pi_calculator PRIVATE pi_algorithm)

enable_testing()
add_executable(pi_algorithm_tests test_pi_algorithm.cpp)
target_link_libraries(pi_algorithm_tests PRIVATE pi_algorithm)
add_test(NAME pi_algorithm_tests COMMAND pi_algorithm_tests
         WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR})

# Additional clean files
cmake_minimum_required(VERSION 3.16)

if("${CONFIG}" STREQUAL "" OR "${CONFIG}" STREQUAL "Release")
  file(REMOVE_RECURSE
  [[CMakeFiles\app_test_v017_autogen.dir\AutogenUsed.txt]]
  [[CMakeFiles\app_test_v017_autogen.dir\ParseCache.txt]]
  "app_test_v017_autogen"
  )
endif()

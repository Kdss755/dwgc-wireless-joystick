cmake_minimum_required(VERSION 3.21)
project(app_test_v017 LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_AUTOMOC ON)
find_package(Qt6 REQUIRED COMPONENTS Core Network)
add_executable(app_test_v017 test_main.cpp
    D:/DWGC/android/DWGC_Mobile/udpclient.cpp
    D:/DWGC/android/DWGC_Mobile/udpclient.h)
target_include_directories(app_test_v017 PRIVATE D:/DWGC/android/DWGC_Mobile)
target_link_libraries(app_test_v017 PRIVATE Qt6::Core Qt6::Network)
cmake_minimum_required(VERSION 3.22)
project(DWGC_Host LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 REQUIRED COMPONENTS Widgets Network)
qt_standard_project_setup()

qt_add_executable(DWGC_Host main.cpp)
target_link_libraries(DWGC_Host PRIVATE Qt6::Widgets Qt6::Network)

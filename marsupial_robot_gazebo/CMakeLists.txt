cmake_minimum_required(VERSION 3.8)
project(marsupial_robot_gazebo)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch worlds config
  DESTINATION share/${PROJECT_NAME})

install(PROGRAMS scripts/keyboard_gamepad.py
  DESTINATION lib/${PROJECT_NAME})

ament_package()

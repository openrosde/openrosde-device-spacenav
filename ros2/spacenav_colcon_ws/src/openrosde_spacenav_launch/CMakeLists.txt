cmake_minimum_required(VERSION 3.10)
project(openrosde_spacenav_launch)

find_package(ament_cmake REQUIRED)

# Install the twist bridge and the startup script of 'spacenavd', which the launch file starts as executables of the package.
install(PROGRAMS
  scripts/spacenav_twist_bridge.py
  scripts/spacenavd_daemon.bash
  DESTINATION lib/${PROJECT_NAME}
)

# Install the launch files.
install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
)

ament_package()

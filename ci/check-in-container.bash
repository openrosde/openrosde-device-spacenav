#!/bin/bash

# This script checks the spacenav device inside the container of a setup that activates it, as part of the CI of OpenRoSDE.
# 'ci/run-extension-checks.bash' of OpenRoSDE runs it once the workspaces of the setup are built and sourced, in a container without any network.
# On ROS 1, it resolves every launch file of 'openrosde_spacenav_launch' with 'roslaunch --files' and '--dump-params', which start no node, checks that the start script of 'spacenavd' is executable where roslaunch looks for it, and compiles the twist bridge.
# On ROS 2, it resolves every launch file with 'ros2 launch --print', which starts no node either, checks the executables that it starts, and runs the twist bridge on the messages of a simulated SpaceMouse with 'ci/check-ros2-twist-bridge.py'.
#
# Usage: bash ./ci/check-in-container.bash <robot-setup>
#
# <robot-setup>: The setup whose container runs the check, such as 'ur5e-ros1' or 'ur5e-ros2'.

################################################################################

# Resolve the folder of the checks.
OPENROSDE_SPACENAV_CI_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Remember the checks that fail, so that every check runs before the script fails.
OPENROSDE_SPACENAV_FAILED_CHECKS=""

# Record a failed check by its name.
function openrosde-spacenav-fail-check () {
  echo "Error: $1"
  OPENROSDE_SPACENAV_FAILED_CHECKS="${OPENROSDE_SPACENAV_FAILED_CHECKS}"$'\n'"  - $1"
}

# Find the package of the device in the sourced workspaces, with the tool of the ROS that they run, whose setup files set 'ROS_VERSION'.
if [ "${ROS_VERSION}" = "2" ]; then
  OPENROSDE_SPACENAV_LAUNCH_DIR="$(ros2 pkg prefix --share openrosde_spacenav_launch)"
else
  OPENROSDE_SPACENAV_LAUNCH_DIR="$(rospack find openrosde_spacenav_launch)"
fi
if [ -z "${OPENROSDE_SPACENAV_LAUNCH_DIR}" ]; then
  echo "Error: The package 'openrosde_spacenav_launch' is not in the sourced workspaces of the setup '$1'."
  exit 1
fi
echo "Checking the spacenav device in the setup '$1' on ROS ${ROS_VERSION}."

################################################################################

# Check the device on ROS 1.
function openrosde-spacenav-check-ros1 () {
  # Resolve every launch file and dump its parameters, which starts no node and needs no ROS master, with and without the reversed axes.
  for OPENROSDE_SPACENAV_LAUNCH_FILE in "${OPENROSDE_SPACENAV_LAUNCH_DIR}"/launch/*.launch; do
    if roslaunch --files "${OPENROSDE_SPACENAV_LAUNCH_FILE}" > /dev/null \
      && roslaunch --dump-params "${OPENROSDE_SPACENAV_LAUNCH_FILE}" > /dev/null \
      && roslaunch --dump-params "${OPENROSDE_SPACENAV_LAUNCH_FILE}" reverse_for_front_view:=true > /dev/null; then
      echo "Resolved '$(basename "${OPENROSDE_SPACENAV_LAUNCH_FILE}")'."
    else
      openrosde-spacenav-fail-check "'$(basename "${OPENROSDE_SPACENAV_LAUNCH_FILE}")' does not resolve its files or its parameters."
    fi
  done

  # Check that the start script of 'spacenavd' is an executable of the package, which 'catkin_find' lists as roslaunch finds it.
  if catkin_find --first-only openrosde_spacenav_launch spacenavd_daemon.bash | grep -q .; then
    echo "Found the executable 'spacenavd_daemon.bash' of 'openrosde_spacenav_launch'."
  else
    openrosde-spacenav-fail-check "'spacenavd_daemon.bash' is not an executable of 'openrosde_spacenav_launch' in the built workspace."
  fi

  # Compile every Python node, into a temporary folder rather than next to the sources.
  OPENROSDE_SPACENAV_PYCACHE_DIR="$(mktemp -d)"
  for OPENROSDE_SPACENAV_SCRIPT_FILE in "${OPENROSDE_SPACENAV_LAUNCH_DIR}"/scripts/*.py; do
    if ! PYTHONPYCACHEPREFIX="${OPENROSDE_SPACENAV_PYCACHE_DIR}" python3 -m py_compile "${OPENROSDE_SPACENAV_SCRIPT_FILE}"; then
      openrosde-spacenav-fail-check "'$(basename "${OPENROSDE_SPACENAV_SCRIPT_FILE}")' does not compile."
    fi
  done
  rm -rf "${OPENROSDE_SPACENAV_PYCACHE_DIR}"
}

# Check the device on ROS 2, whose nodes discover each other on the loopback alone.
function openrosde-spacenav-check-ros2 () {
  export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
  export ROS_DOMAIN_ID=77
  unset ROS_STATIC_PEERS

  # Print the description of every launch file, which starts no node, with and without the reversed axes.
  for OPENROSDE_SPACENAV_LAUNCH_FILE in "${OPENROSDE_SPACENAV_LAUNCH_DIR}"/launch/*.launch.xml; do
    if ros2 launch --print "${OPENROSDE_SPACENAV_LAUNCH_FILE}" > /dev/null \
      && ros2 launch --print "${OPENROSDE_SPACENAV_LAUNCH_FILE}" reverse_for_front_view:=true > /dev/null; then
      echo "Resolved '$(basename "${OPENROSDE_SPACENAV_LAUNCH_FILE}")'."
    else
      openrosde-spacenav-fail-check "'$(basename "${OPENROSDE_SPACENAV_LAUNCH_FILE}")' does not resolve."
    fi
  done

  # Check that the driver, the twist bridge, and the start script of 'spacenavd' are executables where 'ros2 launch' looks for them, and that the daemon is installed.
  for OPENROSDE_SPACENAV_EXECUTABLE in "spacenav spacenav_node" "openrosde_spacenav_launch spacenav_twist_bridge.py" "openrosde_spacenav_launch spacenavd_daemon.bash"; do
    if ros2 pkg executables "${OPENROSDE_SPACENAV_EXECUTABLE% *}" | grep -q -x -F -e "${OPENROSDE_SPACENAV_EXECUTABLE}"; then
      echo "Found the executable '${OPENROSDE_SPACENAV_EXECUTABLE#* }' of '${OPENROSDE_SPACENAV_EXECUTABLE% *}'."
    else
      openrosde-spacenav-fail-check "'${OPENROSDE_SPACENAV_EXECUTABLE#* }' is not an executable of '${OPENROSDE_SPACENAV_EXECUTABLE% *}'."
    fi
  done
  if ! command -v spacenavd > /dev/null; then
    openrosde-spacenav-fail-check "'spacenavd' is not installed."
  fi

  # Run the twist bridge on the messages of a simulated SpaceMouse, on topics that no robot reads.
  if ! PYTHONDONTWRITEBYTECODE=1 timeout 60 python3 "${OPENROSDE_SPACENAV_CI_DIR}/check-ros2-twist-bridge.py"; then
    openrosde-spacenav-fail-check "The twist bridge does not turn the motion of a SpaceMouse into commands."
  fi
}

# Run the checks of the ROS of the setup.
if [ "${ROS_VERSION}" = "2" ]; then
  openrosde-spacenav-check-ros2
else
  openrosde-spacenav-check-ros1
fi

################################################################################

# Report the result, and fail if any check failed.
if [ -n "${OPENROSDE_SPACENAV_FAILED_CHECKS}" ]; then
  echo "These checks of the spacenav device failed:${OPENROSDE_SPACENAV_FAILED_CHECKS}"
  exit 1
fi
echo "Every check of the spacenav device passed."

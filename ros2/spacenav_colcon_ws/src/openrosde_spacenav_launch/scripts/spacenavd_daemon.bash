#!/bin/bash

# This script starts the 'spacenavd' daemon of the 3Dconnexion devices if it is not already running.
# It is used as a node to integrate the startup of 'spacenavd' into 'ros2 launch', by 'spacenav_twist_bridge.launch.xml' with 'start_spacenavd:=true'.

################################################################################

# Start the 'spacenavd' daemon if it is not already running:
if ! pgrep -x spacenavd > /dev/null 2>&1; then
  service spacenavd start
fi

# Keep the node alive until 'ros2 launch' stops it, in place of this shell, so that the signal reaches it:
exec tail -f /dev/null

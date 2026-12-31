# openrosde_spacenav_launch

The `openrosde_spacenav_launch` package bridges the 3Dconnexion devices, such as the 3Dconnexion SpaceMouse, to twist commands on ROS 2, such as the input of MoveIt Servo, around the `spacenavd` daemon and the [`spacenav`](https://index.ros.org/p/spacenav/) driver.
It stands beside the package of the same name in `ros1/spacenav_catkin_ws/` for ROS 1, with the same topics, the same arguments, and the same motion.

- Maintainer: Lotfi El Hafi ([lotfi@coarobo.com](mailto:lotfi@coarobo.com)).
- Author: Lotfi El Hafi ([lotfi@coarobo.com](mailto:lotfi@coarobo.com)).
- License: [Apache License 2.0](../../../../LICENSE).

## Launch Files

| Launch File                        | Description                                                                                                                |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `spacenav_twist_bridge.launch.xml` | `spacenavd`, the `spacenav_node` driver, and the bridge from the SpaceMouse to a `geometry_msgs/msg/TwistStamped` command |

## Twist Bridge

```shell
ros2 launch openrosde_spacenav_launch spacenav_twist_bridge.launch.xml
```

The [README of the package on ROS 1](../../../../ros1/spacenav_catkin_ws/src/openrosde_spacenav_launch/README.md) describes what the launch file starts, how to hold Button 0 to move the robot, and every argument.
On ROS 2, these points differ:

- `use_sim_time:=true` stamps the commands with the clock of a simulation, since MoveIt Servo drops a command whose stamp is too old.
- The driver is the package `spacenav`, whose node is named `/spacenav`, while its topics keep their names.
- `frame_id` names the frame of the commands, `base_link` by default, which MoveIt Servo needs in every command on ROS 2.

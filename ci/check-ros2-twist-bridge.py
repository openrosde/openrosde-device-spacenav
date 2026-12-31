#!/usr/bin/env python3

"""Check the twist bridge of the SpaceMouse on ROS 2 with the messages of a simulated one, in one process, with no launch file, no driver, and no device.

It runs the bridge that the package installs on topics of its own under '/openrosde_spacenav_check', which no robot reads, then checks:
- that a motion with an enable button held since before the start publishes nothing, as after a bridge that started again,
- that a motion without the enable button publishes nothing,
- that a motion with it publishes a 'geometry_msgs/msg/TwistStamped' in the frame of the parameter, with the axes of the robot,
- that a motion below the deadband gives zero,
- that releasing the button publishes a zero twist, then nothing,
- and that a button held for long without a motion has to be pressed again, as one that a device out of range never released.

Usage: check-ros2-twist-bridge.py
"""

import importlib.util
import os
import sys
import time

import rclpy
from ament_index_python.packages import get_package_prefix
from geometry_msgs.msg import Twist, TwistStamped
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from sensor_msgs.msg import Joy

TOPIC_PREFIX = "/openrosde_spacenav_check"


def load_bridge_module():
    bridge_file = os.path.join(get_package_prefix("openrosde_spacenav_launch"), "lib", "openrosde_spacenav_launch", "spacenav_twist_bridge.py")
    specification = importlib.util.spec_from_file_location("spacenav_twist_bridge", bridge_file)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


class BridgeCheck:
    def __init__(self):
        parameters = {"input_twist_topic": TOPIC_PREFIX + "/twist", "joy_topic": TOPIC_PREFIX + "/joy", "output_twist_topic": TOPIC_PREFIX + "/command", "frame_id": "check_frame"}
        self.bridge = load_bridge_module().SpacenavTwistBridge(parameter_overrides=[Parameter(name, value=value) for name, value in parameters.items()])
        self.node = rclpy.create_node("spacenav_check")
        self.commands = []
        self.twist_publisher = self.node.create_publisher(Twist, TOPIC_PREFIX + "/twist", 1)
        self.joy_publisher = self.node.create_publisher(Joy, TOPIC_PREFIX + "/joy", 1)
        self.node.create_subscription(TwistStamped, TOPIC_PREFIX + "/command", self.commands.append, 100)
        self.executor = SingleThreadedExecutor()
        self.executor.add_node(self.bridge)
        self.executor.add_node(self.node)

    def is_connected(self):
        return self.twist_publisher.get_subscription_count() > 0 and self.joy_publisher.get_subscription_count() > 0 and self.bridge.publisher.get_subscription_count() > 0

    def move(self, seconds, is_pressed, value):
        """Send the motion of a SpaceMouse for some seconds, and return the commands that came out of the bridge."""
        self.commands.clear()
        motion = Twist()
        motion.linear.x = value
        motion.angular.z = value
        next_time = 0.0
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if time.monotonic() >= next_time:
                self.joy_publisher.publish(Joy(buttons=[int(is_pressed), 0]))
                self.twist_publisher.publish(motion)
                next_time = time.monotonic() + 0.02
            self.executor.spin_once(timeout_sec=0.005)
        return list(self.commands)

    def run(self):
        end = time.monotonic() + 15.0
        while not self.is_connected():
            if time.monotonic() > end:
                return "the bridge did not connect to its topics"
            self.executor.spin_once(timeout_sec=0.05)

        if self.move(0.5, True, 0.8):
            return "a motion published a command with an enable button that was held since before the start"
        if self.move(0.5, False, 0.8):
            return "a motion without the enable button published a command"

        commands = self.move(1.5, True, 0.8)
        if not commands:
            return "a motion with the enable button published no command"
        last = commands[-1]
        expected = (0.8 - 0.1) / (1.0 - 0.1)
        if last.header.frame_id != "check_frame" or last.header.stamp.sec == 0:
            return "a command holds the frame '%s' and the stamp %d" % (last.header.frame_id, last.header.stamp.sec)
        if abs(last.twist.linear.x + expected) > 0.02 or abs(last.twist.angular.z - expected) > 0.02 or last.twist.linear.y != 0.0:
            return "a command holds (%.3f, %.3f) in place of (%.3f, %.3f)" % (last.twist.linear.x, last.twist.angular.z, -expected, expected)
        print("The bridge sent %d commands while the enable button was held, in the axes of the robot." % len(commands))

        last = self.move(1.5, True, 0.05)[-1]
        if abs(last.twist.linear.x) > 0.001 or abs(last.twist.angular.z) > 0.001:
            return "a motion below the deadband still commands (%.3f, %.3f)" % (last.twist.linear.x, last.twist.angular.z)

        self.move(1.0, True, 0.8)
        commands = self.move(0.5, False, 0.8)
        if not commands or commands[-1].twist != Twist():
            return "releasing the enable button published no zero twist"
        if self.move(0.5, False, 0.8):
            return "the bridge still publishes after the release of the enable button"
        print("The bridge sent a zero twist when the enable button was released, then nothing.")

        self.move(self.bridge.enable_timeout + 0.5, True, 0.0)
        if self.move(0.5, True, 0.8):
            return "a motion publishes a command with an enable button that was held for long before it"
        self.move(0.2, False, 0.0)
        if not self.move(0.5, True, 0.8):
            return "a motion publishes no command once the enable button is pressed again"
        print("The bridge asked for the enable button again after %.0f seconds without a motion." % self.bridge.enable_timeout)
        return None


def main():
    rclpy.init()
    failure = BridgeCheck().run()
    if failure is not None:
        print("Error: The twist bridge fails on ROS 2: " + failure + ".")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

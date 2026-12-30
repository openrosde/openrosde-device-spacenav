#!/usr/bin/env python3

"""Bridge a 3Dconnexion SpaceMouse to a geometry_msgs/msg/TwistStamped command, such as the input of MoveIt Servo.

The node reads the geometry_msgs/msg/Twist of spacenav_node on the topic of its parameter
input_twist_topic (/spacenav/twist) and its buttons on joy_topic (/spacenav/joy), forwards motion
only while the enable button is held (require_enable_button), applies a deadband, a low-pass
filter, and a slew-rate limit to each axis, and publishes a geometry_msgs/msg/TwistStamped stamped
in frame_id (base_link) at a fixed rate on output_twist_topic (/servo_server/delta_twist_cmds).
"""

import math

import rclpy
from geometry_msgs.msg import Twist, TwistStamped
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import Joy

AXES = ("x", "y", "z")


class SpacenavTwistBridge(Node):
    def __init__(self, **node_arguments):
        super().__init__("spacenav_twist_bridge", **node_arguments)
        self.frame_id = self.declare_parameter("frame_id", "base_link").value
        self.require_enable_button = self.declare_parameter("require_enable_button", True).value
        self.enable_button_index = self.declare_parameter("enable_button_index", 0).value
        self.publish_zero_when_disabled = self.declare_parameter("publish_zero_when_disabled", True).value
        input_twist_topic = self.declare_parameter("input_twist_topic", "/spacenav/twist").value
        output_twist_topic = self.declare_parameter("output_twist_topic", "/servo_server/delta_twist_cmds").value
        joy_topic = self.declare_parameter("joy_topic", "/spacenav/joy").value

        # Read the scale of each axis, and the shaping of the linear and of the angular ones.
        self.scales = {part: {axis: self.declare_parameter("%s_%s_scale" % (part, axis), 1.0).value for axis in AXES} for part in ("linear", "angular")}
        self.deadbands = {part: self.declare_parameter("%s_deadband" % part, 0.10).value for part in ("linear", "angular")}
        self.smoothing_time_constants = {part: self.declare_parameter("%s_smoothing_time_constant" % part, 0.08).value for part in ("linear", "angular")}
        self.max_accelerations = {
            "linear": self.declare_parameter("max_linear_acceleration", 4.0).value,
            "angular": self.declare_parameter("max_angular_acceleration", 6.0).value,
        }
        publish_rate = self.declare_parameter("publish_rate", 100.0).value
        self.input_timeout = self.declare_parameter("input_timeout", 0.1).value

        # Seconds without any deflection after which the enable button has to be pressed again, since a mouse out of range never reports its release, or 0 to never ask.
        self.enable_timeout = self.declare_parameter("enable_timeout", 2.0).value

        self.enabled = not self.require_enable_button
        # A button held since before the start does not count, so that a bridge that starts again after its end never goes on with a motion by itself.
        self._needs_release = self.require_enable_button
        self._last_motion_time = self.get_clock().now()
        self._target_twist = Twist()
        self._current_twist = Twist()
        self._last_input_time = None
        self._last_publish_time = self.get_clock().now()
        self.publisher = self.create_publisher(TwistStamped, output_twist_topic, 1)
        self.twist_subscription = self.create_subscription(Twist, input_twist_topic, self._handle_twist, 1)
        self.publish_timer = self.create_timer(1.0 / max(publish_rate, 1.0), self._publish_timer_callback)
        if self.require_enable_button:
            self.joy_subscription = self.create_subscription(Joy, joy_topic, self._handle_joy, 1)

    def _handle_joy(self, joy_message):
        button_pressed = False
        if 0 <= self.enable_button_index < len(joy_message.buttons):
            button_pressed = bool(joy_message.buttons[self.enable_button_index])

        was_enabled = self.enabled
        self._needs_release = self._needs_release and button_pressed
        self.enabled = button_pressed and not self._needs_release
        if self.enabled and not was_enabled:
            self._last_motion_time = self.get_clock().now()

        if was_enabled and not self.enabled:
            self._stop()

    def _stop(self):
        self._reset_twists()
        if self.publish_zero_when_disabled:
            self._publish_twist(Twist())

    def _handle_twist(self, twist_message):
        if self.require_enable_button and not self.enabled:
            return

        # Turn the planar axes of the SpaceMouse into those of the robot, which point the other way.
        for part in ("linear", "angular"):
            for axis in AXES:
                direction = 1.0 if axis == "z" else -1.0
                value = direction * getattr(getattr(twist_message, part), axis) * self.scales[part][axis]
                setattr(getattr(self._target_twist, part), axis, self._shape_axis(value, self.deadbands[part]))
        self._last_input_time = self.get_clock().now()
        if self._target_twist != Twist():
            self._last_motion_time = self._last_input_time

    def _publish_timer_callback(self):
        now = self.get_clock().now()
        dt = max((now - self._last_publish_time).nanoseconds * 1e-9, 1e-3)
        self._last_publish_time = now

        if self.require_enable_button and not self.enabled:
            return

        if self.require_enable_button and self.enable_timeout > 0.0 and (now - self._last_motion_time).nanoseconds * 1e-9 > self.enable_timeout:
            self.enabled = False
            self._needs_release = True
            self._stop()
            self.get_logger().info("The 3Dconnexion device did not move for %.0f seconds, so press its enable button again to go on." % self.enable_timeout)
            return

        target_twist = self._target_twist
        if self._last_input_time is None or (self.input_timeout > 0.0 and (now - self._last_input_time).nanoseconds * 1e-9 > self.input_timeout):
            target_twist = Twist()

        for part in ("linear", "angular"):
            for axis in AXES:
                current_value = getattr(getattr(self._current_twist, part), axis)
                target_value = getattr(getattr(target_twist, part), axis)
                next_value = self._step_axis(current_value, target_value, dt, self.smoothing_time_constants[part], self.max_accelerations[part])
                setattr(getattr(self._current_twist, part), axis, next_value)

        self._publish_twist(self._current_twist)

    def _publish_twist(self, twist_message):
        stamped_twist = TwistStamped()
        stamped_twist.header.stamp = self.get_clock().now().to_msg()
        stamped_twist.header.frame_id = self.frame_id
        stamped_twist.twist = twist_message
        self.publisher.publish(stamped_twist)

    def _reset_twists(self):
        self._target_twist = Twist()
        self._current_twist = Twist()
        self._last_input_time = None
        self._last_publish_time = self.get_clock().now()

    @staticmethod
    def _shape_axis(value, deadband):
        magnitude = abs(value)
        if magnitude <= deadband:
            return 0.0

        if deadband >= 1.0:
            return 0.0

        scaled_magnitude = (magnitude - deadband) / (1.0 - deadband)
        return math.copysign(scaled_magnitude, value)

    @staticmethod
    def _step_axis(current_value, target_value, dt, smoothing_time_constant, max_acceleration):
        if smoothing_time_constant > 0.0:
            alpha = 1.0 - math.exp(-dt / smoothing_time_constant)
            target_value = current_value + alpha * (target_value - current_value)

        delta = target_value - current_value
        if max_acceleration > 0.0:
            max_delta = max_acceleration * dt
            delta = max(-max_delta, min(max_delta, delta))

        return current_value + delta


def main():
    rclpy.init()
    try:
        rclpy.spin(SpacenavTwistBridge())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()

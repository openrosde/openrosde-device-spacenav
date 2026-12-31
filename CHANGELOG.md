# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/2.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [4.0.0] - 2026-12-31

Version 4 of the SpaceMouse runs on ROS 2 beside ROS 1.
It goes with the core 4.0 of OpenRoSDE.
On ROS 1, it has moved a real UR5e.
On ROS 2 it is experimental and for a simulation alone, where a full push asks the arm for 0.64 m/s (#4).

### Added

- The 3Dconnexion SpaceMouse runs on ROS 2 Lyrical, for a simulation alone, since it must not drive a real arm there yet (#5).

### Changed

- **Breaking:** The parts for ROS 1 end with `ros1`, beside those for ROS 2, which end with `ros2` (#5).
  Migration: update the core and this repository together, and name the parts by their new names in a setup of your own.

### Fixed

- The bridge asks for a new press of the enable button after a silent device and after a restart, so that a robot never moves again without a hand on it (#5).

## [3.1.0] - 2026-12-31

The first version of the SpaceMouse in its own repository.
It goes with the core 3.1 of OpenRoSDE.
Keep a hand on the stop button of a real robot: after the device goes silent or restarts, the bridge can move the robot again without a new press of the enable button, which the next version corrects.

### Added

- The 3Dconnexion SpaceMouse runs on ROS 1 Noetic, with a bridge to the twist commands of MoveIt Servo.

[Unreleased]: https://github.com/openrosde/openrosde-device-spacenav/compare/v4.0.0...dev
[4.0.0]: https://github.com/openrosde/openrosde-device-spacenav/compare/v3.1.0...v4.0.0
[3.1.0]: https://github.com/openrosde/openrosde-device-spacenav/releases/tag/v3.1.0

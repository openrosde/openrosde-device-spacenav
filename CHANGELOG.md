# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/2.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- The 3Dconnexion SpaceMouse runs on ROS 2 Lyrical, for a simulation alone, since it must not drive a real arm there yet (#5).

### Changed

- **Breaking:** The parts for ROS 1 end with `ros1`, beside those for ROS 2, which end with `ros2` (#5).
  Migration: update the core and this repository together, and name the parts by their new names in a setup of your own.

### Fixed

- The bridge asks for a new press of the enable button after a silent device and after a restart, so that a robot never moves again without a hand on it (#5).

[Unreleased]: https://github.com/openrosde/openrosde-device-spacenav/commits/dev

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.4] - 2026-12-23

### Fixed

- Open the options dialog on Home Assistant 2025.12 and newer
- Keep looking for the SpinTouch when a connection attempt fails: at startup, after the
  5-minute phone app window or with Force Reconnect. Before, only a new Bluetooth
  advertisement could bring it back
- Always start the 5-minute phone app window after a reading, also when the link dropped or
  Force Reconnect was pressed right after it
- Release the Bluetooth link when subscribing to results fails, so the next attempt starts
  over instead of appearing connected without receiving readings
- Stop the timers when the integration is unloaded, reloaded or removed, and release a
  connection that was still being made, so it no longer reconnects in the background and
  blocks the phone app
- Handle Bluetooth timeouts while reading results
- Accept a reading whose device timestamp is invalid instead of dropping it as a duplicate
- Show Bromine readings between 20 and 33 ppm
- Clear FC/CYA Ratio when Cyanuric Acid is 0 instead of keeping the previous ratio
- Accept a manually entered Bluetooth address in lowercase. If you already added the device
  that way and it never connected, delete it and add it again

### Changed

- Documentation: correct the minimum Home Assistant version (2025.11.0), the manual
  installation steps and what the Disk Series setting does

## [0.1.3] - 2025-11-30

### Fixed

- Correct HACS release zip directory structure
- Add `hacs.json` for proper HACS installation support

## [0.1.2] - 2025-11-29

### Changed

- HA 2025.11 compatibility improvements

### Fixed

- Resolve mypy type errors in CI
- Use `--extra dev` instead of `--dev` for `uv sync`
- CI pipeline issues
- Exclude `__pycache__` from release zip
- Configure HACS zip release with correct filename

## [0.1.0] - 2025-11-29

### Added

- Initial release: LaMotte WaterLink Spin Touch Bluetooth LE integration
- Auto-discovery via Bluetooth service UUID and device name patterns
- Push-based updates with auto-disconnect/reconnect cycle
- Water quality sensors: Free Chlorine, Total Chlorine, Bromine, pH, Total Alkalinity,
  Calcium Hardness, Cyanuric Acid, Salt, Copper, Iron, Phosphate, Borate
- Calculated sensors: Combined Chlorine, FC/CYA Ratio, Water Quality status
- Diagnostic sensors and Force Reconnect button
- SpinDisk series 203, 204, 303, 304, and 402 support
- State persistence via RestoreEntity across restarts
- ESPHome Bluetooth Proxy support

<!-- Version comparison links -->
[Unreleased]: https://github.com/joyfulhouse/lamotte-spintouch/compare/v0.1.4...HEAD
[0.1.4]: https://github.com/joyfulhouse/lamotte-spintouch/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/joyfulhouse/lamotte-spintouch/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/joyfulhouse/lamotte-spintouch/compare/v0.1.0...v0.1.2
[0.1.0]: https://github.com/joyfulhouse/lamotte-spintouch/releases/tag/v0.1.0

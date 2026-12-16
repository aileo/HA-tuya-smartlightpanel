# Changelog

## 1.0.0-rc1

An opt-in release candidate; not the final stable 1.0.0 release.

### Added

- Reconfigure a device's IPv4 address, local key and protocol without replacing
  its entities. Blank replacement keys retain the stored key; failed validation
  leaves previous settings intact.
- Stable `panel_index` metadata and a rename-safe sequential timer blueprint:
  green-to-red countdown, configurable dim/bright red alert, then individual
  panel shutdown in numeric order.
- Direct blueprint import, release/maintainer guide in `AGENT.md`, sanitized
  issue reporting, fast checks and separate real-HA/metadata CI validation.

### Fixed

- Options translations now use the correct Home Assistant structure.
- Blueprint discovery excludes unrelated lights and reports missing, duplicate
  or unavailable panel metadata explicitly.

### Compatibility and installation

- Core individual colour/brightness/off for panels 1-12 is maintainer-reported
  working. Other models/firmware and protocols 3.3/3.4 are not newly verified.
- Existing config entries and panel unique IDs are preserved.
- Enable prereleases in Marketplace/HACS, select `v1.0.0-rc1`, restart Home
  Assistant, then import the matching blueprint from the README.
- Blueprint import/update is separate from integration installation/update.

### Known limitations and RC acceptance

- State is the last issued command, not live physical feedback. Global device
  power must already be on; local sends do not acknowledge physical changes.
- All-panel commands are serialized, so alert pulses may be staggered.
- The default branch may still be older; use the `v1.0.0-rc1` source and docs.
- Physical acceptance of the new reconfiguration/blueprint paths, restart/
  restore, connection recovery and installation through Marketplace is still
  required before promoting this candidate to stable 1.0.0. Automated HA
  checks do not replace those checks.

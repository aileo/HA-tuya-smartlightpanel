# Changelog

## 1.0.0-rc2

An opt-in release candidate; not the final stable 1.0.0 release.

### Changed

- Replace the timer's all-panel dim/bright alert with full off/red/off blinks,
  one panel at a time in numeric-order sweeps. The flash count now counts whole
  sweeps, with one blink per panel in each sweep.
- Keep the 2-second phase default, 1-10-second range and final sequential
  shutdown pass. Other panels stay red until their first blink.

### Upgrade

- Enable prereleases in Marketplace/HACS, select `v1.0.0-rc2` and restart Home
  Assistant. Existing device and entity identities are unchanged.
- Re-import the [rc2 timer blueprint](https://github.com/aileo/HA-tuya-smartlightpanel/blob/v1.0.0-rc2/blueprints/script/tuya_panel_lights/panel_timer.yaml)
  separately, or use the import button in the
  [rc2 README](https://github.com/aileo/HA-tuya-smartlightpanel/tree/v1.0.0-rc2#sequential-timer-script-blueprint).
  Installing the integration does not update an imported blueprint; an old
  copy keeps the rc1 dim/bright alert until replaced.
- The new blueprint still works with integration rc1 or newer. No protocol,
  coordinator or countdown behavior changes are included.

### Known limitations and RC acceptance

- Each sweep has two holds per panel, plus serialized command time. Alert
  duration therefore grows with panel and sweep counts; flashes are deliberately
  sequential, not simultaneous.
- The new blink's physical appearance and Marketplace installation still need
  acceptance on the device. Automated Home Assistant checks do not replace
  hardware testing.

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

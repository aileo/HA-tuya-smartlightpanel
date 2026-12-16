# Repository and release guide

## Scope and layout

This integration controls local Tuya panel lights using verified RAW DP 61
commands. `custom_components/tuya_panel_lights/` is the installed integration;
`blueprints/script/tuya_panel_lights/` contains separately imported scripts.
`tests/test_*.py` are fast, hardware-independent unittest checks. `tests/ha/`
contains separate real Home Assistant tests. `scripts/validate_release.py`
checks release metadata. The README is the user-facing installation guide.

This requested singular filename is linked from the README; do not assume every
coding agent discovers it automatically.

## Development practices

- Preserve unrelated changes. Make scoped commits and focused regression tests.
- Preserve config entry/device IDs and `<device_id>_panel_<index>` unique IDs
  across upgrades and reconfiguration. Use `panel_index`, not entity names, for
  panel order. User-reported support covers panel indices 1-12; do not infer
  compatibility with other devices or untested protocols.
- Keep synchronous TinyTuya work in HA's executor. Preserve serialization,
  rate limiting, cancellation safety and client shutdown after in-flight work.
- Panel state is optimistic: the last successfully issued command, not live
  feedback. Individual commands do not power on the whole device.
- Change protocol vectors only with evidence and focused encoding tests.
  Do not invent global power commands, polling or automatic state correction.
- Never commit credentials or include local keys, device IDs or network details
  in logs, test fixtures or support reports. Use synthetic values in tests.
- Keep strings and English translations consistent, with options text at the
  root `options` key. Update selectors, blueprint requirements and docs whenever
  their behavior changes.
- Preserve the configured key when a reconfigure form leaves its replacement
  blank. Validate before saving; do not overwrite working settings on failure.
- Do not silently install/overwrite blueprints or claim their commands succeeded
  physically. Keep service failures visible.

## Validation

Use an isolated Python environment. Fast checks (also supported on Windows):

```text
python -m pip install -r tests/requirements.txt
python -m unittest discover -s tests -v
python scripts/validate_release.py
```

Real HA checks run on Linux, separately from the stub-based tests:

```text
# Python 3.12, advertised minimum HA 2024.4.0
python -m pip install uv
uv pip install --system -r tests/ha/requirements-minimum.txt --override tests/ha/overrides-minimum.txt
python -c "import homeassistant, pytest; raise SystemExit(pytest.main(['-v', '--timeout=60']))"

# In a separate Python 3.14 environment, HA 2026.12.2
python -m pip install uv
uv pip install --system -r tests/ha/requirements-current.txt
python -c "import homeassistant, pytest; raise SystemExit(pytest.main(['-v', '--timeout=60']))"
```

Current HA uses the official `pytest-homeassistant` package, pinned to the same
HA release. Minimum-version tests use the historical
`pytest-homeassistant-custom-component` package. Never install both in the same
environment or override a fixture's HA pin with an incompatible release.
The minimum overrides replace a removed development-linter pin
and bound an incompatible transitive ACME dependency without changing HA
2024.4.0. Import HA before
pytest so current HA can establish its HTTPX alias before plugins load.
Review these pins and actual CI results when changing
the supported HA range. Keep `hacs.json`, blueprint minimum and README consistent.
CI also runs hassfest and HACS checks. Branding registration is not required for
installation as a custom repository, so the HACS branding check is excluded.

Before stable releases, record physical acceptance for colour/brightness/off,
restart/restore, connection recovery, renamed panel ordering, timer restart/
cancellation, alert and sequential shutdown. Clearly list anything not yet
physically tested in RC notes.

## Publication: commit, push, GitHub release, Marketplace

Only push or publish when the user explicitly requests it. A request to publish
a named version authorizes these steps after its checks pass; do not stop at
instructions or ask for the same authorization again. Never force-push or
move/reuse a published tag.

1. **Prepare and commit.** Update `manifest.json` and `CHANGELOG.md`. Match the
   exact version, for example `1.0.0-rc1` and tag `v1.0.0-rc1`. Check the diff,
   tests, metadata, compatible upgrade behavior and applicable hardware evidence.
   Stage intended files only and follow the applicable commit-attribution rules.
2. **Push and validate.** Push the intended branch without force and wait for
   every required CI job on the exact commit. Fix failures with new commits.
   Verify the source SHA; a GitHub release on a feature branch does not update
   `main`. Follow review/merge requirements before a stable release.
3. **Tag and publish on GitHub.** Confirm the version/tag is unused. Create an
   annotated `v<version>` tag at the tested SHA and push that tag. Publish the
   GitHub release with explicit notes and `--verify-tag`. An RC must use
   `--prerelease --latest=false`; never offer an RC as the latest stable version.
   Use `gh release view` and the remote tag to verify the published release is
   not a draft, points to the right source and has the intended prerelease flag.
4. **Verify Marketplace availability.** Marketplace discovers GitHub releases;
   there is no separate Marketplace artifact upload. For an existing registered
   or custom repository, confirm the expected version/release notes appear after
   catalog refresh. Marketplace checks periodically, so publication may not
   appear immediately. RC users must enable its **Pre-release** entity/switch;
   stable users should remain on the latest stable release.
5. **Verify install/update.** Install the candidate, restart HA and inspect the
   integration version. Older HA installations use HACS prerelease/beta selection
   instead. Registering a new custom repository is a separate first-install
   step, not something repeated for every release.

For example, after a validated commit has been pushed:

```text
git tag -a v1.0.0-rc1 <validated-sha> -m "Release 1.0.0-rc1"
git push origin v1.0.0-rc1
gh release create v1.0.0-rc1 --verify-tag --title "1.0.0-rc1" --notes-file CHANGELOG.md --prerelease --latest=false
gh release view v1.0.0-rc1
```

Use a fresh version for a corrective release; do not rewrite a published tag.
If there is no access to the user's HA instance, explicitly report Marketplace
display/install and physical checks as unobserved, not completed.

## Blueprint distribution

The README import button must target a published file. For a feature-branch RC,
pin it to the release tag so it does not depend on an outdated default branch.
Verify that URL after publication. Installing/updating the integration does not
install/update an imported blueprint: import or re-import it separately, upgrading
the integration first if new blueprint metadata is required. Re-importing can
change every script using that blueprint; mention compatibility changes.

A stable release should align the default branch, versioned docs and source.
An explicitly requested feature-branch RC must not silently merge or change
remote default branches.

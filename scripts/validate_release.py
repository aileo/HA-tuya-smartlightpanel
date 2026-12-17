"""Check release version and user-facing metadata without Home Assistant."""

import json
import os
from pathlib import Path

from awesomeversion import AwesomeVersion
import yaml


ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components/tuya_panel_lights"


class BlueprintLoader(yaml.SafeLoader):
    pass


BlueprintLoader.add_constructor("!input", lambda loader, node: loader.construct_scalar(node))


def main():
    manifest = json.loads((COMPONENT / "manifest.json").read_text())
    version = AwesomeVersion(manifest["version"])
    if not version.valid:
        raise ValueError("Invalid integration version")
    ref = os.environ.get("GITHUB_REF", "")
    if ref.startswith("refs/tags/") and ref.removeprefix("refs/tags/v") != str(version):
        raise ValueError("Release tag must be v followed by the manifest version")

    strings = json.loads((COMPONENT / "strings.json").read_text())
    english = json.loads((COMPONENT / "translations/en.json").read_text())
    if strings != english:
        raise ValueError("English translations and source strings differ")
    if "options" in strings["config"]["step"]["user"]:
        raise ValueError("Options translations must be at the root")
    strings["options"]["step"]["init"]["data"]["panel_count"]
    strings["config"]["step"]["reconfigure"]["data"]["local_key"]

    hacs = json.loads((ROOT / "hacs.json").read_text())
    minimum = hacs["homeassistant"]
    if not minimum or not manifest["issue_tracker"] or not manifest["codeowners"]:
        raise ValueError("Missing compatibility or support metadata")
    for path in (ROOT / "blueprints/script/tuya_panel_lights").glob("*.yaml"):
        blueprint = yaml.load(path.read_text(), Loader=BlueprintLoader)
        if blueprint["blueprint"]["homeassistant"]["min_version"] != minimum:
            raise ValueError(f"{path.name} and HACS minimum Home Assistant versions differ")
    if f"## {version}" not in (ROOT / "CHANGELOG.md").read_text():
        raise ValueError("Changelog is missing the current integration version")
    print(f"Metadata valid for {version}; minimum Home Assistant {minimum}.")


if __name__ == "__main__":
    main()

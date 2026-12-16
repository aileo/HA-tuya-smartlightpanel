"""Generate matching upstream fixtures when their PyPI release lags HA."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile


FIXTURE_COMMIT = "a5d0326f2bff12642358a2296807c7dd8067cdbc"
REQUIREMENTS = Path(__file__).with_name("requirements-current.txt").resolve()


def run(*args, cwd=None, env=None):
    subprocess.run(args, cwd=cwd, env=env, check=True)


def main():
    version = next(
        line.removeprefix("homeassistant==").strip()
        for line in REQUIREMENTS.read_text().splitlines()
        if line.startswith("homeassistant==")
    )
    with tempfile.TemporaryDirectory(prefix="ha-test-fixtures-") as directory:
        root = Path(directory)
        run("git", "init", "--quiet", str(root))
        run(
            "git", "remote", "add", "origin",
            "https://github.com/MatthewFlamm/pytest-homeassistant-custom-component.git",
            cwd=root,
        )
        run("git", "fetch", "--quiet", "--depth=1", "origin", FIXTURE_COMMIT, cwd=root)
        run("git", "checkout", "--quiet", "--detach", "FETCH_HEAD", cwd=root)
        run(
            "git", "clone", "--quiet", "--depth=1", "--branch", version,
            "https://github.com/home-assistant/core.git", str(root / "tmp_dir"),
        )
        run(
            "uv", "pip", "install", "--system",
            "-r", str(root / "requirements_generate.txt"),
        )
        env = {**os.environ, "PYTHONPATH": str(root / "src")}
        run(
            sys.executable, "generate_phacc/generate_phacc.py", "--regen",
            cwd=root, env=env,
        )
        run(
            "uv", "pip", "install", "--system",
            "-r", str(REQUIREMENTS), str(root),
        )


if __name__ == "__main__":
    main()

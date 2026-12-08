"""Guard: pyproject.toml [project].dependencies must mirror requirements.txt."""

import tomllib
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def test_pyproject_dependencies_match_requirements() -> None:
    requirements = {
        line.strip()
        for line in (BACKEND / "requirements.txt").read_text("utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }
    project = tomllib.loads((BACKEND / "pyproject.toml").read_text("utf-8"))
    assert set(project["project"]["dependencies"]) == requirements

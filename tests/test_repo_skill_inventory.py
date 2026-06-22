import json
import subprocess
import sys
from pathlib import Path


def test_inventory_detects_skill_and_dependencies(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "SKILL.md").write_text("---\nname: demo\ndescription: demo\n---\n", encoding="utf-8")
    (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
    (repo / "requirements.txt").write_text("requests\n", encoding="utf-8")
    scripts = repo / "scripts"
    scripts.mkdir()
    (scripts / "run.py").write_text("print('ok')\n", encoding="utf-8")

    script = Path(__file__).parents[1] / "scripts" / "repo_skill_inventory.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo", str(repo)],
        text=True,
        capture_output=True,
        check=True,
    )
    data = json.loads(proc.stdout)

    assert "SKILL.md" in data["skill_candidates"]
    assert "README.md" in data["recommended_files"]
    assert "requirements.txt" in data["dependency_files"]
    assert "scripts/run.py" in data["scripts"]
    assert data["summary"]["truncated"] is False

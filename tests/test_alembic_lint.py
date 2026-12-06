from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_revision_0005_imports_are_ruff_clean() -> None:
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "alembic/versions/0005_vector_store_reliability.py",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

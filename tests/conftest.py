"""Make ``src/`` importable and expose the repo root to tests.

pytest auto-loads this file. It adds ``src/`` to ``sys.path`` so ``import isms``
works without an editable install, and provides a ``repo_root`` fixture.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return ROOT

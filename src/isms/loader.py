"""Safe loading of the repository's YAML and JSON source files.

PyYAML is the declared dependency and is used when importable. When it is not
available (for example an offline sandbox that cannot reach PyPI), a vendored
stdlib parser handles the YAML subset this repo uses. JSON is read with the
standard library.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:  # pragma: no cover - exercised by whichever path is installed
    import yaml as _pyyaml

    _HAVE_PYYAML = True
except ImportError:  # pragma: no cover
    from . import _yamlmini as _pyyaml  # type: ignore[no-redef]

    _HAVE_PYYAML = False


class LoadError(Exception):
    """Raised when a source file cannot be read or parsed."""


def using_pyyaml() -> bool:
    """Report whether the full PyYAML backend is in use (vs the stdlib fallback)."""
    return _HAVE_PYYAML


def load_yaml(path: str | Path) -> Any:
    """Load a YAML file with ``yaml.safe_load`` semantics."""
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as exc:
        raise LoadError(f"cannot read {p}: {exc}") from exc
    try:
        return _pyyaml.safe_load(text)
    except Exception as exc:
        raise LoadError(f"cannot parse YAML {p}: {exc}") from exc


def load_json(path: str | Path) -> Any:
    """Load a JSON file."""
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as exc:
        raise LoadError(f"cannot read {p}: {exc}") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise LoadError(f"cannot parse JSON {p}: {exc}") from exc

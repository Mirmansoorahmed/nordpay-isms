"""Minimal stdlib-only JSON Schema validator — offline fallback for jsonschema.

Supports the Draft-07 keyword subset used by this repo's schemas: ``type``,
``required``, ``properties``, ``additionalProperties``, ``items``, ``enum``,
``minItems``/``maxItems``, ``minLength``, ``minimum``/``maximum``, ``pattern``,
local ``$ref`` (``#/definitions/...``) and ``definitions``. The declared
dependency is ``jsonschema``; this keeps validation runnable when it cannot be
installed. Error messages mirror the style of ``jsonschema`` closely enough for
the CLI's purposes.
"""

from __future__ import annotations

import re
from typing import Any


class SchemaValidationError(Exception):
    """Raised with the first validation failure found, path-qualified."""

    def __init__(self, message: str, path: str = ""):
        self.message = message
        self.path = path
        super().__init__(f"{path or '<root>'}: {message}")


_TYPE_MAP = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "number": (int, float),
    "integer": int,
}


def _check_type(value: Any, expected: str, path: str) -> None:
    if expected == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            raise SchemaValidationError(f"{value!r} is not of type 'integer'", path)
        return
    if expected == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise SchemaValidationError(f"{value!r} is not of type 'number'", path)
        return
    if expected == "boolean":
        if not isinstance(value, bool):
            raise SchemaValidationError(f"{value!r} is not of type 'boolean'", path)
        return
    py = _TYPE_MAP.get(expected)
    if py is None:
        return
    if expected != "boolean" and isinstance(value, bool) and py in (int, (int, float)):
        raise SchemaValidationError(f"{value!r} is not of type '{expected}'", path)
    if not isinstance(value, py):
        raise SchemaValidationError(f"{value!r} is not of type '{expected}'", path)


def _resolve_ref(ref: str, root: dict) -> dict:
    if not ref.startswith("#/"):
        raise SchemaValidationError(f"unsupported $ref {ref!r}")
    node: Any = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def _validate(value: Any, schema: dict, root: dict, path: str) -> None:
    if "$ref" in schema:
        _validate(value, _resolve_ref(schema["$ref"], root), root, path)
        return

    if "type" in schema:
        _check_type(value, schema["type"], path)

    if "enum" in schema and value not in schema["enum"]:
        raise SchemaValidationError(f"{value!r} is not one of {schema['enum']}", path)

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise SchemaValidationError(
                f"{value!r} is too short (min {schema['minLength']})", path
            )
        if "pattern" in schema and not re.search(schema["pattern"], value):
            raise SchemaValidationError(
                f"{value!r} does not match {schema['pattern']!r}", path
            )

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise SchemaValidationError(
                f"{value} is less than the minimum of {schema['minimum']}", path
            )
        if "maximum" in schema and value > schema["maximum"]:
            raise SchemaValidationError(
                f"{value} is greater than the maximum of {schema['maximum']}", path
            )

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise SchemaValidationError(
                f"array too short (min {schema['minItems']})", path
            )
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise SchemaValidationError(
                f"array too long (max {schema['maxItems']})", path
            )
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for i, item in enumerate(value):
                _validate(item, item_schema, root, f"{path}[{i}]")

    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value:
                raise SchemaValidationError(f"'{req}' is a required property", path)
        props = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in props:
                _validate(item, props[key], root, f"{path}.{key}" if path else key)
            elif additional is False:
                raise SchemaValidationError(
                    f"additional property '{key}' is not allowed", path
                )
            elif isinstance(additional, dict):
                _validate(item, additional, root, f"{path}.{key}" if path else key)


def validate(instance: Any, schema: dict) -> None:
    """Validate ``instance`` against ``schema``; raise on the first error."""
    _validate(instance, schema, schema, "")

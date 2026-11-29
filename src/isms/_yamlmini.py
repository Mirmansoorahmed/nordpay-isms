"""Minimal stdlib-only YAML reader — offline fallback when PyYAML is absent.

This is NOT a full YAML implementation. It supports exactly the subset used by
this repository's source files: nested mappings, block sequences, inline
(flow) mappings and sequences on a single line, scalars (strings, ints, floats,
booleans, null), block scalars (``>`` / ``>-`` / ``|``), quoted strings and
comments. The real dependency is PyYAML; this keeps the CLI runnable in an
offline sandbox that cannot install it. Both paths must parse the repo's YAML
identically, which the test-suite exercises.
"""

from __future__ import annotations

from typing import Any


class YamlMiniError(ValueError):
    """Raised when the minimal parser cannot handle an input."""


def _strip_comment(line: str) -> str:
    out = []
    in_single = False
    in_double = False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif (
            ch == "#"
            and not in_single
            and not in_double
            and (i == 0 or line[i - 1] in " \t")
        ):
            break
        out.append(ch)
        i += 1
    return "".join(out)


def _parse_scalar(token: str) -> Any:
    token = token.strip()
    if token == "" or token == "~" or token.lower() == "null":
        return None
    if token.lower() == "true":
        return True
    if token.lower() == "false":
        return False
    if len(token) >= 2 and token[0] == '"' and token[-1] == '"':
        return token[1:-1].replace('\\"', '"')
    if len(token) >= 2 and token[0] == "'" and token[-1] == "'":
        return token[1:-1].replace("''", "'")
    try:
        return int(token)
    except ValueError:
        pass
    try:
        return float(token)
    except ValueError:
        pass
    return token


def _parse_flow(token: str) -> Any:
    token = token.strip()
    if token.startswith("[") and token.endswith("]"):
        inner = token[1:-1].strip()
        if not inner:
            return []
        return [_parse_flow(p) for p in _split_flow(inner)]
    if token.startswith("{") and token.endswith("}"):
        inner = token[1:-1].strip()
        result: dict[str, Any] = {}
        if not inner:
            return result
        for part in _split_flow(inner):
            if ":" not in part:
                raise YamlMiniError(f"bad flow mapping entry: {part!r}")
            k, _, v = part.partition(":")
            result[_parse_scalar(k)] = _parse_flow(v)
        return result
    return _parse_scalar(token)


def _split_flow(inner: str) -> list[str]:
    parts = []
    depth = 0
    in_single = False
    in_double = False
    cur = []
    for ch in inner:
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        if not in_single and not in_double:
            if ch in "[{":
                depth += 1
            elif ch in "]}":
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append("".join(cur).strip())
                cur = []
                continue
        cur.append(ch)
    if cur:
        parts.append("".join(cur).strip())
    return parts


class _Line:
    __slots__ = ("content", "indent", "raw")

    def __init__(self, indent: int, content: str, raw: str):
        self.indent = indent
        self.content = content
        self.raw = raw


def _tokenise(text: str) -> list[_Line]:
    lines: list[_Line] = []
    for raw in text.splitlines():
        stripped = _strip_comment(raw)
        if stripped.strip() == "":
            continue
        if stripped.strip() == "---":
            continue
        indent = len(stripped) - len(stripped.lstrip(" "))
        lines.append(_Line(indent, stripped.strip(), raw))
    return lines


def _parse_block(lines: list[_Line], start: int, indent: int) -> tuple[Any, int]:
    if start >= len(lines):
        return None, start
    first = lines[start]
    if first.content.startswith("- "):
        return _parse_sequence(lines, start, indent)
    if first.content == "-":
        return _parse_sequence(lines, start, indent)
    return _parse_mapping(lines, start, indent)


def _parse_sequence(lines: list[_Line], start: int, indent: int) -> tuple[list[Any], int]:
    result: list[Any] = []
    i = start
    while i < len(lines):
        line = lines[i]
        if line.indent < indent or not (line.content == "-" or line.content.startswith("- ")):
            break
        if line.indent > indent:
            raise YamlMiniError(f"unexpected indent in sequence: {line.raw!r}")
        rest = line.content[1:].strip()
        if rest == "":
            value, i = _parse_block(lines, i + 1, indent + 2)
            result.append(value)
        elif ":" in rest and not rest.startswith(("[", "{", '"', "'")) and _looks_like_mapping(rest):
            # Inline start of a mapping item: "- key: value"
            synthetic = _Line(line.indent + 2, rest, line.raw)
            lines2 = lines[:i] + [synthetic] + lines[i + 1 :]
            value, ni = _parse_mapping(lines2, i, line.indent + 2)
            result.append(value)
            i = ni
            continue
        else:
            result.append(_parse_flow(rest))
            i += 1
    return result, i


def _looks_like_mapping(rest: str) -> bool:
    key, _, _ = rest.partition(":")
    return key.strip() != "" and "{" not in key and "[" not in key


def _parse_mapping(lines: list[_Line], start: int, indent: int) -> tuple[dict[str, Any], int]:
    result: dict[str, Any] = {}
    i = start
    while i < len(lines):
        line = lines[i]
        if line.indent < indent:
            break
        if line.indent > indent:
            raise YamlMiniError(f"unexpected indent in mapping: {line.raw!r}")
        if line.content.startswith("- ") or line.content == "-":
            break
        if ":" not in line.content:
            raise YamlMiniError(f"expected key: value, got {line.raw!r}")
        key, _, value = line.content.partition(":")
        key = _parse_scalar(key.strip())
        value = value.strip()
        if value in (">", ">-", ">+", "|", "|-", "|+"):
            block, i = _parse_block_scalar(lines, i + 1, indent, value)
            result[key] = block
        elif value == "":
            # Nested block or empty
            if i + 1 < len(lines) and lines[i + 1].indent > indent:
                sub, i = _parse_block(lines, i + 1, lines[i + 1].indent)
                result[key] = sub
            else:
                result[key] = None
                i += 1
        else:
            result[key] = _parse_flow(value)
            i += 1
    return result, i


def _parse_block_scalar(lines: list[_Line], start: int, parent_indent: int, style: str) -> tuple[str, int]:
    collected: list[str] = []
    i = start
    block_indent = None
    while i < len(lines):
        line = lines[i]
        if line.indent <= parent_indent:
            break
        if block_indent is None:
            block_indent = line.indent
        text = line.raw[block_indent:] if len(line.raw) >= block_indent else line.content
        collected.append(text.rstrip())
        i += 1
    if style.startswith(">"):
        folded = " ".join(part for part in collected if part != "")
        text = folded
    else:
        text = "\n".join(collected)
    if style.endswith("-"):
        text = text.rstrip("\n")
    return text, i


def safe_load(stream: Any) -> Any:
    """Parse the supported YAML subset from a string or file-like object."""
    if hasattr(stream, "read"):
        text = stream.read()
    else:
        text = stream
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    lines = _tokenise(text)
    if not lines:
        return None
    value, _ = _parse_block(lines, 0, lines[0].indent)
    return value

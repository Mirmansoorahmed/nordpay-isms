"""Residual-risk heat map (R-CLI.4).

Counts only: a 5x5 grid of how many risks fall in each
likelihood x impact cell, using **residual** likelihood/impact. No colour or
severity claims beyond the acceptance bands defined in the risk method.
"""

from __future__ import annotations

from typing import Any


def build_grid(register: dict) -> list[list[int]]:
    """Return ``grid[impact-1][likelihood-1] = count`` for residual risk.

    Row index 0 is impact 1 (lowest), column index 0 is likelihood 1. This
    orientation means ``grid[impact][likelihood]`` as described in the design,
    using 1-based values offset by one.
    """
    grid = [[0 for _ in range(5)] for _ in range(5)]
    for risk in register.get("risks", []):
        res = risk["residual"]
        likelihood = res["likelihood"]
        impact = res["impact"]
        if not (1 <= likelihood <= 5 and 1 <= impact <= 5):
            raise ValueError(
                f"risk {risk.get('id')} has out-of-range residual likelihood/impact"
            )
        grid[impact - 1][likelihood - 1] += 1
    return grid


def total_risks(grid: list[list[int]]) -> int:
    return sum(sum(row) for row in grid)


def as_rows(grid: list[list[int]]) -> list[dict[str, Any]]:
    """Flatten the grid to rows for tabular export, highest impact first."""
    rows = []
    for impact in range(5, 0, -1):
        row = {"impact": impact}
        for likelihood in range(1, 6):
            row[f"L{likelihood}"] = grid[impact - 1][likelihood - 1]
        rows.append(row)
    return rows

"""R-TEST.2: heat-map grid counts on fixed inputs, with exact expected values."""

from pathlib import Path

from isms import heatmap, loader

ROOT = Path(__file__).resolve().parent.parent


def test_grid_counts_fixed_input():
    register = {
        "risks": [
            {"id": "a", "residual": {"likelihood": 1, "impact": 1}},
            {"id": "b", "residual": {"likelihood": 1, "impact": 1}},
            {"id": "c", "residual": {"likelihood": 5, "impact": 5}},
            {"id": "d", "residual": {"likelihood": 2, "impact": 4}},
        ]
    }
    grid = heatmap.build_grid(register)
    assert grid[0][0] == 2          # impact 1, likelihood 1
    assert grid[4][4] == 1          # impact 5, likelihood 5
    assert grid[3][1] == 1          # impact 4, likelihood 2
    assert heatmap.total_risks(grid) == 4
    # Every other cell is empty.
    assert sum(sum(r) for r in grid) == 4


def test_grid_rejects_out_of_range():
    register = {"risks": [{"id": "x", "residual": {"likelihood": 6, "impact": 1}}]}
    try:
        heatmap.build_grid(register)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for out-of-range likelihood")


def test_as_rows_orientation():
    register = {"risks": [{"id": "a", "residual": {"likelihood": 3, "impact": 5}}]}
    grid = heatmap.build_grid(register)
    rows = heatmap.as_rows(grid)
    # First row is highest impact (5).
    assert rows[0]["impact"] == 5
    assert rows[0]["L3"] == 1
    assert rows[-1]["impact"] == 1


def test_real_register_total_is_twenty():
    register = loader.load_yaml(ROOT / "risk/register.yaml")
    grid = heatmap.build_grid(register)
    assert heatmap.total_risks(grid) == 20

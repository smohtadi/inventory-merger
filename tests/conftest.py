from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import Workbook


def _create_sample_excel(
    path: Path,
    junk_rows: int = 3,
    data_rows: list[list] | None = None,
) -> Path:
    """Build a sample Excel file with N junk rows before the real header row."""
    wb = Workbook()
    ws = wb.active
    for _ in range(junk_rows):
        ws.append(["Store Report", "Branch:", None, None])
    ws.append(["Cod.Barra", "Descripcion", "Compras", "Saldo", "Extra"])
    rows = data_rows or [
        ["ABC123", "Product A", 10, 5, ""],
        ["DEF456", "Product B", 20, 15, ""],
        ["GHI789", "Product C", 5, 3, ""],
    ]
    for row in rows:
        ws.append(row)
    wb.save(path)
    return path


# ── Fixtures: individual junk-row counts ──────────────────────────────────────

@pytest.fixture
def sample_excel_0_junk(tmp_path: Path) -> Path:
    return _create_sample_excel(tmp_path / "branch_0junk.xlsx", junk_rows=0)


@pytest.fixture
def sample_excel_1_junk(tmp_path: Path) -> Path:
    return _create_sample_excel(tmp_path / "branch_1junk.xlsx", junk_rows=1)


@pytest.fixture
def sample_excel_5_junk(tmp_path: Path) -> Path:
    return _create_sample_excel(tmp_path / "branch_5junk.xlsx", junk_rows=5)


# ── Factory fixture ───────────────────────────────────────────────────────────

@pytest.fixture
def excel_factory(tmp_path: Path):
    """Return a callable that creates sample Excel files inside tmp_path.

    Usage::

        def test_something(excel_factory):
            path = excel_factory(junk_rows=2, data_rows=[["X001", "Item", 5, 3, ""]])
    """
    counter = {"n": 0}

    def _factory(
        junk_rows: int = 3,
        data_rows: list[list] | None = None,
        name: str | None = None,
    ) -> Path:
        counter["n"] += 1
        filename = name or f"test_{counter['n']}.xlsx"
        return _create_sample_excel(tmp_path / filename, junk_rows, data_rows)

    return _factory


# ── Multi-branch fixture ───────────────────────────────────────────────────────

@pytest.fixture
def two_branch_files(tmp_path: Path) -> list[tuple[str, str]]:
    """Return (filepath, sucursal_name) pairs for two sample branch files."""
    f1 = _create_sample_excel(
        tmp_path / "north.xlsx",
        junk_rows=2,
        data_rows=[
            ["ZZZ001", "Widget Z", 10, 5, ""],
            ["AAA002", "Widget A", 20, 15, ""],
        ],
    )
    f2 = _create_sample_excel(
        tmp_path / "south.xlsx",
        junk_rows=1,
        data_rows=[
            ["MMM003", "Widget M", 7, 3, ""],
        ],
    )
    return [(str(f1), "North"), (str(f2), "South")]

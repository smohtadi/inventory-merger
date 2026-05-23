from __future__ import annotations

import pytest

from src.gui.app import _detect_color, _detect_sucursal


# ── _detect_sucursal ─────────────────────────────────────────────────────────

class TestDetectSucursal:
    def test_standard_spacing(self):
        assert _detect_sucursal("/data/SUC 5 inventory.xlsx") == "SUC 5"

    def test_no_space(self):
        assert _detect_sucursal("/data/SUC5_inventory.xlsx") == "SUC5"

    def test_multiple_spaces(self):
        assert _detect_sucursal("/data/SUC    9.xlsx") == "SUC    9"

    def test_two_digit_branch(self):
        assert _detect_sucursal("/data/SUC 10 report.xlsx") == "SUC 10"

    def test_no_suc_returns_stem(self):
        assert _detect_sucursal("/data/branch_inventory.xlsx") == "branch_inventory"

    def test_stem_only_no_extension(self):
        assert _detect_sucursal("/data/SUC 9") == "SUC 9"

    def test_case_sensitive_lowercase_not_matched(self):
        # Pattern is uppercase-only; 'suc 5' should fall back to stem
        assert _detect_sucursal("/data/suc 5.xlsx") == "suc 5"


# ── _detect_color ────────────────────────────────────────────────────────────

class TestDetectColor:
    # SUC 5 variants
    @pytest.mark.parametrize("name", ["SUC5.xlsx", "SUC 5.xlsx", "SUC    5.xlsx"])
    def test_suc5_variants(self, name):
        assert _detect_color(f"/tmp/{name}") == "#FFFE00"

    # SUC 9 variants
    @pytest.mark.parametrize("name", ["SUC9.xlsx", "SUC 9.xlsx", "SUC   9.xlsx"])
    def test_suc9_variants(self, name):
        assert _detect_color(f"/tmp/{name}") == "#91CF50"

    # SUC 10 variants — must not be shadowed by SUC 1 (no SUC 1 entry, but ordering matters)
    @pytest.mark.parametrize("name", ["SUC10.xlsx", "SUC 10.xlsx", "SUC  10.xlsx"])
    def test_suc10_variants(self, name):
        assert _detect_color(f"/tmp/{name}") == "#05AFEF"

    def test_unknown_branch_returns_empty(self):
        assert _detect_color("/tmp/OTHER.xlsx") == ""

    def test_no_suc_returns_empty(self):
        assert _detect_color("/tmp/inventory.xlsx") == ""

    def test_suc10_not_shadowed_by_suc_9(self):
        # Ensure 'SUC 10' doesn't accidentally match the 'SUC 9' pattern
        assert _detect_color("/tmp/SUC 10.xlsx") == "#05AFEF"

    def test_uses_filename_not_directory(self):
        # A 'SUC 5' component in the directory path should not trigger a match
        # when the filename itself is unrelated
        assert _detect_color("/tmp/SUC 5/inventory.xlsx") == ""

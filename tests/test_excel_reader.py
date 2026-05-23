from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

from src.processor.excel_reader import REQUIRED_HEADERS, find_header_row, read_excel_file


class TestFindHeaderRow:
    @staticmethod
    def _raw(path: Path) -> pd.DataFrame:
        return pd.read_excel(str(path), header=None)

    def test_header_at_row_0(self, sample_excel_0_junk: Path) -> None:
        assert find_header_row(self._raw(sample_excel_0_junk)) == 0

    def test_header_at_row_1(self, sample_excel_1_junk: Path) -> None:
        assert find_header_row(self._raw(sample_excel_1_junk)) == 1

    def test_header_at_row_5(self, sample_excel_5_junk: Path) -> None:
        assert find_header_row(self._raw(sample_excel_5_junk)) == 5

    def test_raises_when_headers_absent(self, tmp_path: Path) -> None:
        wb = Workbook()
        ws = wb.active
        ws.append(["No", "Real", "Headers", "Here"])
        ws.append(["More", "Junk"])
        path = tmp_path / "no_headers.xlsx"
        wb.save(str(path))
        with pytest.raises(ValueError, match="Could not find a header row"):
            find_header_row(pd.read_excel(str(path), header=None))

    def test_case_sensitive_lowercase_does_not_match(self, tmp_path: Path) -> None:
        """Lowercase variants must NOT be treated as valid headers."""
        wb = Workbook()
        ws = wb.active
        ws.append(["cod.barra", "compras", "saldo"])  # all lowercase — wrong case
        path = tmp_path / "lowercase.xlsx"
        wb.save(str(path))
        with pytest.raises(ValueError):
            find_header_row(pd.read_excel(str(path), header=None))

    def test_partial_headers_do_not_match(self, tmp_path: Path) -> None:
        """A row with only two of the three required headers must not match."""
        wb = Workbook()
        ws = wb.active
        ws.append(["Cod.Barra", "Compras"])  # missing Saldo
        path = tmp_path / "partial.xlsx"
        wb.save(str(path))
        with pytest.raises(ValueError):
            find_header_row(pd.read_excel(str(path), header=None))


class TestReadExcelFile:
    def test_returns_all_required_columns(self, sample_excel_5_junk: Path) -> None:
        df = read_excel_file(str(sample_excel_5_junk))
        for col in REQUIRED_HEADERS:
            assert col in df.columns

    def test_no_all_nan_rows(self, excel_factory) -> None:
        path = excel_factory(junk_rows=2)
        df = read_excel_file(str(path))
        assert not df.isnull().all(axis=1).any()

    def test_data_rows_loaded_correctly(self, excel_factory) -> None:
        path = excel_factory(
            junk_rows=1,
            data_rows=[["X001", "Item X", 5, 3, ""]],
        )
        df = read_excel_file(str(path))
        assert len(df) == 1
        assert df.iloc[0]["Cod.Barra"] == "X001"

    def test_raises_on_missing_headers(self, tmp_path: Path) -> None:
        wb = Workbook()
        wb.active.append(["Random", "Data", "Only"])
        path = tmp_path / "bad.xlsx"
        wb.save(str(path))
        with pytest.raises(ValueError):
            read_excel_file(str(path))

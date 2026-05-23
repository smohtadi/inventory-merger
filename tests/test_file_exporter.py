from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook

from src.exporter.file_exporter import export_to_excel, export_workbook


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Sucursal": ["North", "South", "North"],
            "Cod.Barra": ["AAA", "BBB", "CCC"],
            "Compras": [10, 20, 30],
            "Saldo": [5, 15, 25],
        }
    )


class TestExportToExcel:
    def test_creates_file(self, sample_df: pd.DataFrame, tmp_path: Path) -> None:
        path = str(tmp_path / "out.xlsx")
        export_to_excel(sample_df, path)
        assert Path(path).exists()

    def test_contains_correct_columns(
        self, sample_df: pd.DataFrame, tmp_path: Path
    ) -> None:
        path = str(tmp_path / "out.xlsx")
        export_to_excel(sample_df, path)
        result = pd.read_excel(path)
        assert list(result.columns) == list(sample_df.columns)

    def test_contains_correct_row_count(
        self, sample_df: pd.DataFrame, tmp_path: Path
    ) -> None:
        path = str(tmp_path / "out.xlsx")
        export_to_excel(sample_df, path)
        result = pd.read_excel(path)
        assert len(result) == len(sample_df)

    def test_row_colors_applied(self, sample_df: pd.DataFrame, tmp_path: Path) -> None:
        path = str(tmp_path / "colored.xlsx")
        colors = {"North": "#FF0000", "South": "#00FF00"}
        export_to_excel(sample_df, path, branch_colors=colors)

        wb = load_workbook(path)
        ws = wb.active
        col_map = {cell.value: cell.column for cell in ws[1]}
        suc_col = col_map["Sucursal"]

        for row in ws.iter_rows(min_row=2):
            sucursal = row[suc_col - 1].value
            rgb = row[0].fill.fgColor.rgb  # e.g. 'FFFF0000'
            if sucursal == "North":
                assert rgb.endswith("FF0000")
            elif sucursal == "South":
                assert rgb.endswith("00FF00")

    def test_font_is_arial_11(self, sample_df: pd.DataFrame, tmp_path: Path) -> None:
        path = str(tmp_path / "font.xlsx")
        export_to_excel(sample_df, path)
        wb = load_workbook(path)
        ws = wb.active
        for row in ws.iter_rows():
            for cell in row:
                assert cell.font.name == "Arial", f"Expected Arial, got {cell.font.name!r}"
                assert cell.font.size == 11, f"Expected size 11, got {cell.font.size!r}"

    def test_no_error_when_colors_is_none(
        self, sample_df: pd.DataFrame, tmp_path: Path
    ) -> None:
        path = str(tmp_path / "no_colors.xlsx")
        export_to_excel(sample_df, path, branch_colors=None)
        assert Path(path).exists()

    def test_no_error_when_colors_is_empty_dict(
        self, sample_df: pd.DataFrame, tmp_path: Path
    ) -> None:
        path = str(tmp_path / "empty_colors.xlsx")
        export_to_excel(sample_df, path, branch_colors={})
        assert Path(path).exists()


class TestExportWorkbook:
    def test_creates_file(self, sample_df: pd.DataFrame, tmp_path: Path) -> None:
        path = str(tmp_path / "out.xlsx")
        export_workbook({"Combinado": sample_df, "Consolidado": sample_df}, path)
        assert Path(path).exists()

    def test_all_sheets_present(self, sample_df: pd.DataFrame, tmp_path: Path) -> None:
        path = str(tmp_path / "out.xlsx")
        sheets = {"Combinado": sample_df, "Consolidado": sample_df, "Pedido": sample_df}
        export_workbook(sheets, path)
        wb = load_workbook(path)
        assert wb.sheetnames == ["Combinado", "Consolidado", "Pedido"]

    def test_sheet_row_counts(self, sample_df: pd.DataFrame, tmp_path: Path) -> None:
        path = str(tmp_path / "out.xlsx")
        pedido_df = sample_df.iloc[:1]
        export_workbook(
            {"Combinado": sample_df, "Consolidado": sample_df, "Pedido": pedido_df}, path
        )
        wb = load_workbook(path)
        assert len(list(wb["Combinado"].iter_rows(min_row=2))) == len(sample_df)
        assert len(list(wb["Pedido"].iter_rows(min_row=2))) == len(pedido_df)

    def test_combinado_colors_applied(self, sample_df: pd.DataFrame, tmp_path: Path) -> None:
        path = str(tmp_path / "colored.xlsx")
        colors = {"North": "#FF0000", "South": "#00FF00"}
        export_workbook({"Combinado": sample_df}, path, combinado_colors=colors)
        wb = load_workbook(path)
        ws = wb["Combinado"]
        col_map = {cell.value: cell.column for cell in ws[1]}
        suc_col = col_map["Sucursal"]
        for row in ws.iter_rows(min_row=2):
            sucursal = row[suc_col - 1].value
            rgb = row[0].fill.fgColor.rgb
            if sucursal == "North":
                assert rgb.endswith("FF0000")
            elif sucursal == "South":
                assert rgb.endswith("00FF00")

    def test_colors_not_applied_to_other_sheets(
        self, sample_df: pd.DataFrame, tmp_path: Path
    ) -> None:
        path = str(tmp_path / "colored.xlsx")
        other_df = pd.DataFrame({"Val": [1, 2]})
        export_workbook(
            {"Combinado": sample_df, "Consolidado": other_df},
            path,
            combinado_colors={"North": "#FF0000"},
        )
        wb = load_workbook(path)
        ws = wb["Consolidado"]
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                assert cell.fill.fill_type != "solid"

    def test_font_applied_to_all_sheets(
        self, sample_df: pd.DataFrame, tmp_path: Path
    ) -> None:
        path = str(tmp_path / "font.xlsx")
        export_workbook({"Combinado": sample_df, "Consolidado": sample_df}, path)
        wb = load_workbook(path)
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for cell in row:
                    assert cell.font.name == "Arial"
                    assert cell.font.size == 11

    def test_no_error_when_colors_none(
        self, sample_df: pd.DataFrame, tmp_path: Path
    ) -> None:
        path = str(tmp_path / "no_colors.xlsx")
        export_workbook({"Combinado": sample_df}, path, combinado_colors=None)
        assert Path(path).exists()


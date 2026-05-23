from __future__ import annotations

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill

_EXCEL_FONT = Font(name="Arial", size=11)


def export_to_excel(
    df: pd.DataFrame,
    path: str,
    branch_colors: dict[str, str] | None = None,
) -> None:
    """Export DataFrame to an Excel file with optional per-branch row coloring.

    Args:
        df: DataFrame to export.
        path: Output .xlsx file path.
        branch_colors: Mapping of Sucursal name → hex color string (e.g. '#FFDD99').
                       Rows whose 'Sucursal' value has a mapping are filled with
                       that color. Rows with no mapping keep the default background.
    """
    df.to_excel(path, index=False)

    wb = load_workbook(path)
    ws = wb.active

    # Apply font to every cell (header + data rows)
    for row in ws.iter_rows():
        for cell in row:
            cell.font = _EXCEL_FONT

    # Apply per-branch row colors when provided
    if branch_colors:
        col_index: dict[str, int] = {
            cell.value: cell.column for cell in ws[1] if cell.value is not None
        }
        sucursal_col = col_index.get("Sucursal")

        if sucursal_col is not None:
            fills: dict[str, PatternFill] = {
                name: PatternFill(
                    start_color=color.lstrip("#"),
                    end_color=color.lstrip("#"),
                    fill_type="solid",
                )
                for name, color in branch_colors.items()
                if color
            }

            for row in ws.iter_rows(min_row=2):
                cell_value = row[sucursal_col - 1].value
                fill = fills.get(str(cell_value) if cell_value is not None else "")
                if fill:
                    for cell in row:
                        cell.fill = fill

    wb.save(path)


def export_workbook(
    sheets: dict[str, pd.DataFrame],
    path: str,
    combinado_colors: dict[str, str] | None = None,
) -> None:
    """Export multiple DataFrames as named sheets in a single .xlsx workbook.

    Args:
        sheets: Ordered mapping of sheet_name → DataFrame.
        path: Output .xlsx file path.
        combinado_colors: Per-branch hex colors applied only to the 'Combinado' sheet.
    """
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet_name, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)

    wb = load_workbook(path)

    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                cell.font = _EXCEL_FONT

    if combinado_colors and "Combinado" in wb.sheetnames:
        ws = wb["Combinado"]
        col_index: dict[str, int] = {
            cell.value: cell.column for cell in ws[1] if cell.value is not None
        }
        sucursal_col = col_index.get("Sucursal")

        if sucursal_col is not None:
            fills: dict[str, PatternFill] = {
                name: PatternFill(
                    start_color=color.lstrip("#"),
                    end_color=color.lstrip("#"),
                    fill_type="solid",
                )
                for name, color in combinado_colors.items()
                if color
            }
            for row in ws.iter_rows(min_row=2):
                cell_value = row[sucursal_col - 1].value
                fill = fills.get(str(cell_value) if cell_value is not None else "")
                if fill:
                    for cell in row:
                        cell.fill = fill

    wb.save(path)


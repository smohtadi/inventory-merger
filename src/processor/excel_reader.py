from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_HEADERS: frozenset[str] = frozenset({"Cod.Barra", "Compras", "Saldo"})


def find_header_row(raw_df: pd.DataFrame) -> int:
    """Return the 0-based row index whose cells contain all required column headers.

    The match is exact and case-sensitive.

    Raises:
        ValueError: If no row containing all required headers is found.
    """
    for idx in range(len(raw_df)):
        row_values = {str(v) for v in raw_df.iloc[idx].values if pd.notna(v)}
        if REQUIRED_HEADERS.issubset(row_values):
            return idx
    raise ValueError(
        f"Could not find a header row containing all required columns: "
        f"{sorted(REQUIRED_HEADERS)}"
    )


def _read_raw(filepath: str) -> tuple[pd.DataFrame, str]:
    """Read a file into a raw (no-header) DataFrame and return the format token.

    Format tokens: 'csv', 'openpyxl', 'xlrd'.

    Raises:
        ValueError: If the file extension is not .xlsx, .xls, or .csv.
    """
    ext = Path(filepath).suffix.lower()
    if ext == ".csv":
        return pd.read_csv(filepath, header=None, dtype=str), "csv"
    if ext == ".xlsx":
        return pd.read_excel(filepath, header=None, engine="openpyxl"), "openpyxl"
    if ext == ".xls":
        # Some .xls files are actually xlsx with the wrong extension; try both.
        try:
            return pd.read_excel(filepath, header=None, engine="xlrd"), "xlrd"
        except Exception:
            return pd.read_excel(filepath, header=None, engine="openpyxl"), "openpyxl"
    raise ValueError(
        f"Unsupported file extension: {ext!r}. Accepted: .xlsx, .xls, .csv"
    )


def read_excel_file(filepath: str) -> pd.DataFrame:
    """Read an Excel or CSV file, auto-detecting the real header row.

    The file may contain arbitrary junk rows before the actual column headers.
    Supports .xlsx, .xls (including uppercase .XLS), and .csv.
    Trailing all-NaN rows are dropped.

    Args:
        filepath: Path to the input file.

    Returns:
        DataFrame with correct column names and no all-NaN rows.

    Raises:
        ValueError: If the required header row cannot be found or the
                    file extension is unsupported.
    """
    raw, fmt = _read_raw(filepath)
    header_row = find_header_row(raw)

    if fmt == "csv":
        df: pd.DataFrame = pd.read_csv(filepath, header=header_row)
    elif fmt == "openpyxl":
        df = pd.read_excel(filepath, header=header_row, engine="openpyxl")
    else:  # xlrd
        df = pd.read_excel(filepath, header=header_row, engine="xlrd")

    df = df.dropna(how="all").reset_index(drop=True)
    return df

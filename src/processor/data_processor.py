from __future__ import annotations

import datetime

import pandas as pd

from src.processor.excel_reader import read_excel_file

SUCURSAL_COLUMN = "Sucursal"


def tag_dataframe(df: pd.DataFrame, sucursal_name: str) -> pd.DataFrame:
    """Append a 'Sucursal' column as the last column of the DataFrame.

    Does not mutate the original DataFrame.
    """
    df = df.copy()
    df[SUCURSAL_COLUMN] = sucursal_name
    return df


def combine_dataframes(dfs: list[pd.DataFrame]) -> pd.DataFrame:
    """Concatenate DataFrames and sort by 'Cod.Barra' A-Z (case-sensitive).

    Raises:
        ValueError: If the list is empty.
    """
    if not dfs:
        raise ValueError("No DataFrames to combine.")
    combined = pd.concat(dfs, ignore_index=True)
    combined = combined.sort_values(
        "Cod.Barra",
        ascending=True,
        key=lambda col: col.astype(str),
    )
    return combined.reset_index(drop=True)


def process_files(pairs: list[tuple[str, str]]) -> pd.DataFrame:
    """Read, tag, and combine multiple Excel files into a single DataFrame.

    Args:
        pairs: List of (filepath, sucursal_name) tuples.

    Returns:
        Combined DataFrame with a 'Sucursal' column sorted by 'Cod.Barra' A-Z.
    """
    tagged: list[pd.DataFrame] = []
    for filepath, sucursal_name in pairs:
        df = read_excel_file(filepath)
        tagged.append(tag_dataframe(df, sucursal_name))
    return combine_dataframes(tagged)


def consolidate(df: pd.DataFrame) -> pd.DataFrame:
    """Group a combined DataFrame by 'Cod.Barra' and compute consolidated metrics.

    Args:
        df: Combined DataFrame as returned by process_files.

    Returns:
        One row per unique 'Cod.Barra' with columns:
        Cod.Barra, Inicial, Compras, Saldo, Entrada, Salida, Pedir, Verificar.

    Raises:
        KeyError: If 'Inicial' is not present in df.
    """
    months = datetime.date.today().month

    def sum_nonneg(series: pd.Series) -> float:
        return series.clip(lower=0).sum()

    def any_negative(series: pd.Series) -> bool:
        return bool((series < 0).any())

    grouped = df.groupby("Cod.Barra", as_index=False).agg(
        Descripcion=("Unnamed: 0", "first"),
        Inicial=("Inicial", sum_nonneg),
        Compras=("Compras", sum_nonneg),
        Saldo=("Saldo", sum_nonneg),
        _neg_Inicial=("Inicial", any_negative),
        _neg_Compras=("Compras", any_negative),
        _neg_Saldo=("Saldo", any_negative),
    )

    grouped["Entrada"] = grouped["Inicial"] + grouped["Compras"]
    grouped["Salida"] = grouped["Entrada"] - grouped["Saldo"]
    grouped["SalidaPorMes"] = grouped["Salida"] / months

    pedir_mask = (grouped["Salida"] > 0) & (
        grouped["SalidaPorMes"] * 3 >= grouped["Saldo"]
    )
    grouped["Pedir"] = pedir_mask.map({True: "Si", False: "No"})

    had_negative = (
        grouped["_neg_Inicial"] | grouped["_neg_Compras"] | grouped["_neg_Saldo"]
    )
    grouped["Verificar"] = had_negative.map({True: "Si", False: "No"})
    grouped.drop(columns=["_neg_Inicial", "_neg_Compras", "_neg_Saldo"], inplace=True)

    return grouped.reset_index(drop=True)


def filter_pedido(consolidated: pd.DataFrame) -> pd.DataFrame:
    """Return rows from a consolidated DataFrame where 'Pedir' == 'Si'.

    Args:
        consolidated: DataFrame as returned by consolidate.

    Returns:
        Subset of rows with Pedir == 'Si', index reset.
    """
    return consolidated[consolidated["Pedir"] == "Si"].reset_index(drop=True)

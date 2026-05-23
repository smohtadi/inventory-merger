from __future__ import annotations

import pandas as pd
import pytest

from src.processor.data_processor import (
    SUCURSAL_COLUMN,
    combine_dataframes,
    consolidate,
    filter_pedido,
    process_files,
    tag_dataframe,
)


class TestTagDataframe:
    @staticmethod
    def _make_df() -> pd.DataFrame:
        return pd.DataFrame(
            {"Cod.Barra": ["A", "B"], "Compras": [1, 2], "Saldo": [0, 1]}
        )

    def test_sucursal_is_last_column(self) -> None:
        df = tag_dataframe(self._make_df(), "TestBranch")
        assert df.columns[-1] == SUCURSAL_COLUMN

    def test_sucursal_column_has_correct_value(self) -> None:
        df = tag_dataframe(self._make_df(), "TestBranch")
        assert (df[SUCURSAL_COLUMN] == "TestBranch").all()

    def test_original_dataframe_not_mutated(self) -> None:
        original = self._make_df()
        tag_dataframe(original, "TestBranch")
        assert SUCURSAL_COLUMN not in original.columns

    def test_existing_columns_are_preserved(self) -> None:
        df = tag_dataframe(self._make_df(), "X")
        assert "Cod.Barra" in df.columns
        assert "Compras" in df.columns
        assert "Saldo" in df.columns


class TestCombineDataframes:
    def test_all_rows_preserved(self) -> None:
        df1 = pd.DataFrame({"Cod.Barra": ["A", "B"], "Sucursal": ["X", "X"]})
        df2 = pd.DataFrame({"Cod.Barra": ["C"], "Sucursal": ["Y"]})
        assert len(combine_dataframes([df1, df2])) == 3

    def test_sorted_by_cod_barra_ascending(self) -> None:
        df1 = pd.DataFrame({"Cod.Barra": ["ZZZ", "AAA"], "Sucursal": ["X", "X"]})
        df2 = pd.DataFrame({"Cod.Barra": ["MMM"], "Sucursal": ["Y"]})
        result = combine_dataframes([df1, df2])
        assert list(result["Cod.Barra"]) == ["AAA", "MMM", "ZZZ"]

    def test_index_is_reset(self) -> None:
        df1 = pd.DataFrame({"Cod.Barra": ["B"], "Sucursal": ["X"]})
        df2 = pd.DataFrame({"Cod.Barra": ["A"], "Sucursal": ["Y"]})
        result = combine_dataframes([df1, df2])
        assert list(result.index) == [0, 1]

    def test_raises_on_empty_list(self) -> None:
        with pytest.raises(ValueError, match="No DataFrames to combine"):
            combine_dataframes([])


class TestProcessFiles:
    def test_combines_all_rows(self, two_branch_files: list) -> None:
        result = process_files(two_branch_files)
        assert len(result) == 3  # 2 from North + 1 from South

    def test_sucursal_column_present(self, two_branch_files: list) -> None:
        result = process_files(two_branch_files)
        assert SUCURSAL_COLUMN in result.columns

    def test_both_branches_tagged(self, two_branch_files: list) -> None:
        result = process_files(two_branch_files)
        assert set(result[SUCURSAL_COLUMN]) == {"North", "South"}

    def test_result_sorted_by_cod_barra(self, two_branch_files: list) -> None:
        result = process_files(two_branch_files)
        codes = result["Cod.Barra"].astype(str).tolist()
        assert codes == sorted(codes)


# ── Fixtures for consolidate / filter_pedido ─────────────────────────────────

@pytest.fixture
def consolidation_input() -> pd.DataFrame:
    """Rows designed for deterministic Pedir/Verificar regardless of current month.

    AAA: high Salida, low Saldo  → Pedir='Si',  Verificar='No'
    BBB: Saldo > Entrada          → Salida<0,    Pedir='No',  Verificar='No'
    CCC: negative Inicial (clipped) → Pedir='Si', Verificar='Si'
    """
    return pd.DataFrame(
        {
            "Cod.Barra": ["AAA", "BBB", "CCC"],
            "Unnamed: 0": ["Product A", "Product B", "Product C"],
            "Inicial": [100.0, 5.0, -5.0],
            "Compras": [5.0, 5.0, 10.0],
            "Saldo": [1.0, 1000.0, 0.1],
            "Sucursal": ["North", "South", "East"],
        }
    )


class TestConsolidate:
    def test_one_row_per_cod_barra(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        assert len(result) == 3

    def test_output_columns_present(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        expected = {
            "Cod.Barra", "Descripcion", "Inicial", "Compras", "Saldo",
            "Entrada", "Salida", "SalidaPorMes", "Pedir", "Verificar",
        }
        assert expected.issubset(set(result.columns))

    def test_no_internal_columns_leaked(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        assert "_neg_Inicial" not in result.columns
        assert "_neg_Compras" not in result.columns
        assert "_neg_Saldo" not in result.columns

    def test_entrada_equals_inicial_plus_compras(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        row = result.loc[result["Cod.Barra"] == "AAA"].iloc[0]
        assert row["Entrada"] == pytest.approx(row["Inicial"] + row["Compras"])

    def test_salida_equals_entrada_minus_saldo(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        row = result.loc[result["Cod.Barra"] == "AAA"].iloc[0]
        assert row["Salida"] == pytest.approx(row["Entrada"] - row["Saldo"])

    def test_pedir_si_for_high_salida(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        assert result.loc[result["Cod.Barra"] == "AAA", "Pedir"].iloc[0] == "Si"

    def test_pedir_no_when_salida_not_positive(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        assert result.loc[result["Cod.Barra"] == "BBB", "Pedir"].iloc[0] == "No"

    def test_verificar_si_when_any_negative_input(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        assert result.loc[result["Cod.Barra"] == "CCC", "Verificar"].iloc[0] == "Si"

    def test_verificar_no_when_all_nonneg(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        assert result.loc[result["Cod.Barra"] == "AAA", "Verificar"].iloc[0] == "No"

    def test_negative_inicial_clipped_to_zero_in_sum(self, consolidation_input: pd.DataFrame) -> None:
        result = consolidate(consolidation_input)
        assert result.loc[result["Cod.Barra"] == "CCC", "Inicial"].iloc[0] == pytest.approx(0.0)


class TestFilterPedido:
    def test_returns_only_pedir_si_rows(self, consolidation_input: pd.DataFrame) -> None:
        consolidated = consolidate(consolidation_input)
        result = filter_pedido(consolidated)
        assert (result["Pedir"] == "Si").all()
        assert "No" not in result["Pedir"].values

    def test_all_columns_preserved(self, consolidation_input: pd.DataFrame) -> None:
        consolidated = consolidate(consolidation_input)
        result = filter_pedido(consolidated)
        assert list(result.columns) == list(consolidated.columns)

    def test_empty_when_no_pedir_si(self) -> None:
        df = pd.DataFrame({"Cod.Barra": ["X"], "Pedir": ["No"]})
        result = filter_pedido(df)
        assert len(result) == 0

    def test_index_is_reset(self, consolidation_input: pd.DataFrame) -> None:
        consolidated = consolidate(consolidation_input)
        result = filter_pedido(consolidated)
        assert list(result.index) == list(range(len(result)))


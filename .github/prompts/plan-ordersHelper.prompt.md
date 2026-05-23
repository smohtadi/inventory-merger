# Plan: Inventory Merger GUI App

**TL;DR**: A modular Python app using pandas + tkinter that reads multiple Excel files (skipping junk header rows by detecting the row containing `Cod.Barra`, `Compras`, and `Saldo`), tags each row with a user-provided branch name (`Sucursal`), concatenates all rows, and exports to Excel or CSV. When exporting to Excel, each branch's rows can optionally be highlighted with a user-chosen background color. Distributed as a PyInstaller executable for macOS and Windows.

---

## Project Structure
```
orders_helper/
├── src/
│   ├── main.py
│   ├── gui/app.py
│   ├── processor/excel_reader.py
│   ├── processor/data_processor.py
│   └── exporter/file_exporter.py
├── tests/
│   ├── conftest.py
│   ├── test_excel_reader.py
│   ├── test_data_processor.py
│   └── test_file_exporter.py
├── build/
│   ├── orders_helper.spec
│   ├── build_macos.sh
│   └── build_windows.bat
├── requirements.txt
├── requirements-dev.txt
└── .python-version        # optional pin for pyenv users
```

> **Environment**: use a `venv` — `python -m venv .venv` then `source .venv/bin/activate` (macOS/Linux) or `.venv\Scripts\activate` (Windows).

---

## Phase 1 — Scaffold
1. Create all directories and empty `__init__.py` files
2. `requirements.txt`: `pandas`, `openpyxl`, `pyinstaller`
3. `requirements-dev.txt`: `pytest`, `pytest-cov`
4. Bootstrap: `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`

## Phase 2 — Core Processing
4. **`excel_reader.py`**:
   - `REQUIRED_HEADERS = {'Cod.Barra', 'Compras', 'Saldo'}` — exact, case-sensitive sentinel set
   - `find_header_row(raw_df)` — iterates rows, returns the index of the first row whose non-null cell values contain **all** of the required headers
   - `read_excel_file(filepath)` — reads raw with `header=None`, calls `find_header_row`, re-reads with the correct `header=N`; raises `ValueError` with a clear message if the header row is not found
5. **`data_processor.py`**:
   - `tag_dataframe(df, sucursal_name)` — adds a `Sucursal` column (inserted as the first column)
   - `combine_dataframes(dfs)` — `pd.concat` followed by `sort_values('Cod.Barra')` (A-Z, case-sensitive); grouping deferred
   - `process_files(pairs: list[tuple[filepath, sucursal_name]])` — orchestrates reading, tagging, and combining

## Phase 3 — Exporter
6. **`file_exporter.py`**:
   - `export_to_csv(df, path)` — straightforward `df.to_csv`
   - `export_to_excel(df, path, branch_colors: dict[str, str] | None)` — writes with `openpyxl`; if `branch_colors` is provided, applies a `PatternFill` background to every row whose `Sucursal` value has a mapped hex color
   - `export(df, path, fmt, branch_colors)` — routes to the correct writer; `branch_colors` is ignored for CSV

## Phase 4 — GUI *(parallel with Phase 5)*
7. **`app.py`** — `MainWindow(tk.Tk)`:
   - Scrollable file list where each row shows the filename, an editable **Sucursal** name entry (defaults to filename stem), and a **color swatch button** that opens `tkinter.colorchooser.askcolor`; the button background updates to the chosen color; defaults to no color (white/empty)
   - **Add Files** button → `askopenfilenames` filtered to `.xlsx`/`.xls`
   - **Remove Selected** button
   - **Output Format** radio buttons (Excel / CSV); color swatches are visually disabled/greyed out when CSV is selected (colors only apply to Excel)
   - **Choose Output Location** button → `asksaveasfilename`
   - **Generate** button → collects `(filepath, sucursal, color)` per row, calls `process_files` + `export`, shows a success/error `messagebox`
   - Status bar at the bottom
8. **`main.py`**: entry point — instantiates and runs `MainWindow`

## Phase 5 — Tests *(parallel with Phase 4)*
9. **`conftest.py`**: `create_sample_excel(tmp_path, junk_rows)` fixture using `openpyxl` to build small test files with the required headers (`Cod.Barra`, `Compras`, `Saldo`) after N junk rows
10. **`test_excel_reader.py`**: header detection with 0, 1, 5 junk rows; raises `ValueError` when required headers are absent; case-sensitivity check (e.g. `cod.barra` should NOT match)
11. **`test_data_processor.py`**: `tag_dataframe` inserts `Sucursal` as first column with correct value; `combine_dataframes` preserves all rows from all inputs and sorts by `Cod.Barra` A-Z; `process_files` end-to-end
12. **`test_file_exporter.py`**: CSV output has correct data; Excel output has correct data; Excel output with `branch_colors` applies fills to the correct rows

## Phase 6 — Build Config
13. **`orders_helper.spec`**: PyInstaller spec — `windowed=True`, explicit hidden imports for `openpyxl` and `pandas`
14. **`build_macos.sh`** / **`build_windows.bat`**: invoke `pyinstaller` with the spec file

---

## Key Decisions
- **tkinter** chosen over PyQt/wxPython — stdlib, zero extra GUI dependency, sufficient for this simple UI
- No aggregation — all rows kept, tagged by `Sucursal`; after concatenation the combined DataFrame is **sorted by `Cod.Barra` A-Z** (case-sensitive); grouping by `Cod.Barra` deferred to a later iteration
- Header detection is **case-sensitive** and requires ALL THREE of `Cod.Barra`, `Compras`, `Saldo` to be present in the same row
- `Sucursal` name defaults to filename stem but is always user-editable
- Per-branch row colors are optional; only applied to Excel output using `openpyxl` `PatternFill`; stored as hex strings (e.g. `'#FFDD99'`)
- Header scan strategy: `pd.read_excel(header=None)` first pass, then re-read with `header=<found_row>`

---

## Verification
1. `source .venv/bin/activate && pip install -r requirements-dev.txt && pytest tests/ -v` — all tests pass
2. Manually run `python src/main.py`, load 2–3 sample Excel files with junk rows, set `Sucursal` names and colors, generate output; verify Excel output has all rows, `Sucursal` as first column, and correct row background colors per branch
3. Run `build/build_macos.sh` and confirm a `.app` bundle is created and launches without Python installed

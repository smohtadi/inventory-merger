from __future__ import annotations

import os
import re
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, ttk
from typing import Callable

from src.exporter.file_exporter import export_workbook
from src.processor.data_processor import consolidate, filter_pedido, process_files

# ── Sucursal / color auto-detection ─────────────────────────────────────────

_COLOR_MAP: list[tuple[str, str]] = [
    # Checked in order; more specific substrings must come first.
    ("SUC 10", "#05AFEF"),
    ("SUC 9", "#91CF50"),
    ("SUC 5", "#FFFE00"),
]

COLOR_PRIMARY_BG = "#007AFF" if sys.platform == "darwin" else "#0078D4"
COLOR_PRIMARY_FG = "#000000" if sys.platform == "darwin" else "#FFFFFF"
COLOR_ACTIVE_BG = "#0063CC" if sys.platform == "darwin" else "#005A9E"


def _detect_sucursal(filepath: str) -> str:
    """Extract 'SUC N' from the filename stem, or fall back to the stem itself."""
    stem = Path(filepath).stem
    match = re.search(r"SUC\s*\d+", stem)
    return match.group(0) if match else stem


def _detect_color(filepath: str) -> str:
    """Return a default hex color for known SUC branches, or empty string.

    Tolerates any amount of whitespace between 'SUC' and the branch number
    (e.g. 'SUC5', 'SUC 5', 'SUC    5' all match the 'SUC 5' entry).
    """
    name = Path(filepath).name
    for key, color in _COLOR_MAP:
        # "SUC 10" → r"SUC\s*10" so zero-or-more spaces are accepted
        pattern = re.sub(r"\s+", r"\\s*", key)
        if re.search(pattern, name):
            return color
    return ""


# ── Button color helper ───────────────────────────────────────────────────────


def _set_button_color(btn: tk.Button, color: str | None) -> None:
    """Apply a background color to a Button cross-platform.

    On macOS, tk.Button requires 'highlightbackground' to visually change
    the button color because native styling overrides 'bg'.
    """
    if color:
        kwargs: dict = {"bg": color, "activebackground": color}
        if sys.platform == "darwin":
            kwargs["highlightbackground"] = color
    else:
        kwargs = {"bg": "SystemButtonFace", "activebackground": "SystemButtonFace"}
        if sys.platform == "darwin":
            kwargs["highlightbackground"] = "SystemButtonFace"
    btn.configure(**kwargs)


class FileRow:
    """A single row in the file list: filename label, Sucursal entry, color picker, remove."""

    def __init__(
        self,
        parent: tk.Frame,
        filepath: str,
        on_remove: Callable[["FileRow"], None],
    ) -> None:
        self.filepath = filepath
        self._color: str = _detect_color(filepath)

        self.frame = tk.Frame(parent, bd=1, relief=tk.GROOVE, pady=3)
        self.frame.pack(fill=tk.X, padx=4, pady=2)

        # Right-anchored controls (packed first so they are never squeezed off)
        tk.Button(
            self.frame,
            text="✕",
            fg="red",
            width=2,
            command=lambda: on_remove(self),
        ).pack(side=tk.RIGHT, padx=(0, 4))

        self.color_btn = tk.Button(
            self.frame,
            text="Color",
            width=6,
            command=self._pick_color,
        )
        self.color_btn.pack(side=tk.RIGHT, padx=(0, 6))
        if self._color:
            _set_button_color(self.color_btn, self._color)

        # Left-anchored controls: filename → Sucursal label → entry
        tk.Label(self.frame, text=Path(filepath).name, anchor="w", width=28).pack(
            side=tk.LEFT, padx=(6, 8)
        )
        tk.Label(self.frame, text="Sucursal:").pack(side=tk.LEFT, padx=(0, 2))
        self.sucursal_var = tk.StringVar(value=_detect_sucursal(filepath))
        tk.Entry(self.frame, textvariable=self.sucursal_var, width=16).pack(
            side=tk.LEFT
        )

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _pick_color(self) -> None:
        result = colorchooser.askcolor(
            color=self._color if self._color else None,
            title=f'Pick color for "{Path(self.filepath).stem}"',
        )
        if result and result[1]:
            self._color = result[1].upper()
            _set_button_color(self.color_btn, self._color)

    # ── Public API ────────────────────────────────────────────────────────────

    def set_color_enabled(self, enabled: bool) -> None:
        """Enable or disable the color picker button."""
        self.color_btn.configure(state=tk.NORMAL if enabled else tk.DISABLED)
        if not enabled:
            _set_button_color(self.color_btn, None)

    @property
    def sucursal(self) -> str:
        value = self.sucursal_var.get().strip()
        return value if value else _detect_sucursal(self.filepath)

    @property
    def color(self) -> str:
        return self._color

    def destroy(self) -> None:
        self.frame.destroy()


class MainWindow(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Consolidador de Movimientos")
        self.minsize(720, 500)
        self._file_rows: list[FileRow] = []
        self._build_ui()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        # Toolbar
        toolbar = tk.Frame(self, pady=6, padx=8)
        toolbar.pack(fill=tk.X)
        tk.Button(toolbar, text="Agregar Archivos…", command=self._add_files, width=14).pack(
            side=tk.LEFT
        )

        # Scrollable file list
        list_frame = tk.LabelFrame(self, text="Archivos", padx=4, pady=4)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 4))

        self._canvas = tk.Canvas(list_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self._canvas.yview
        )
        self._canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._inner = tk.Frame(self._canvas)
        self._window_id = self._canvas.create_window(
            (0, 0), window=self._inner, anchor="nw"
        )
        self._inner.bind(
            "<Configure>",
            lambda _e: self._canvas.configure(scrollregion=self._canvas.bbox("all")),
        )
        self._canvas.bind(
            "<Configure>",
            lambda e: self._canvas.itemconfig(self._window_id, width=e.width),
        )

        # Bottom panel
        bottom = tk.Frame(self, padx=8, pady=6)
        bottom.pack(fill=tk.X)

        tk.Button(
            bottom,
            text="Consolidar",
            command=self._generate,
            width=10,
            bg=COLOR_PRIMARY_BG,
            fg=COLOR_PRIMARY_FG,
            activebackground=COLOR_ACTIVE_BG,
            activeforeground=COLOR_PRIMARY_FG,
            relief="flat",
        ).pack(side=tk.RIGHT)

        # Status bar
        self._status_var = tk.StringVar(value="Listo.")
        tk.Label(
            self,
            textvariable=self._status_var,
            anchor="w",
            relief=tk.SUNKEN,
            bd=1,
            fg="gray",
            padx=6,
        ).pack(fill=tk.X, side=tk.BOTTOM)

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def _add_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Seleccionar archivos Excel o CSV",
            filetypes=[
                (
                    "Archivos Excel & CSV",
                    "*.xlsx *.XLSX *.xls *.XLS *.csv *.CSV",
                ),
                ("Todos los archivos", "*.*"),
            ],
        )
        existing = {row.filepath for row in self._file_rows}
        added = 0
        for path in paths:
            if path not in existing:
                row = FileRow(self._inner, path, self._remove_row)
                self._file_rows.append(row)
                added += 1
        if added:
            self._set_status(f"{len(self._file_rows)} archivo(s) cargado(s).")

    def _remove_row(self, row: FileRow) -> None:
        row.destroy()
        self._file_rows.remove(row)
        self._set_status(f"{len(self._file_rows)} archivo(s) cargado(s).")

    def _generate(self) -> None:
        if not self._file_rows:
            messagebox.showwarning("Sin archivos", "Por favor, agregue al menos un archivo de Excel.")
            return

        output_path = filedialog.asksaveasfilename(
            title="Guardar como",
            filetypes=[("Archivos Excel", "*.xlsx")],
            defaultextension=".xlsx",
        )
        if not output_path:
            return

        pairs = [(row.filepath, row.sucursal) for row in self._file_rows]
        branch_colors: dict[str, str] | None = {
            row.sucursal: row.color for row in self._file_rows if row.color
        } or None

        self._set_status("Procesando…")
        self.update_idletasks()

        try:
            combined = process_files(pairs)
            consolidated = consolidate(combined)
            pedido = filter_pedido(consolidated)
            sheets = {
                "Combinado": combined,
                "Consolidado": consolidated,
                "Pedido": pedido,
            }
            export_workbook(sheets, output_path, branch_colors)
            self._set_status(
                f"Listo — {len(combined)} en Combinado, "
                f"{len(consolidated)} en Consolidado, "
                f"{len(pedido)} en Pedido."
            )
            messagebox.showinfo(
                "Éxito",
                f"Guardado en:\n{output_path}\n\n"
                f"Combinado: {len(combined)} filas\n"
                f"Consolidado: {len(consolidated)} filas\n"
                f"Pedido: {len(pedido)} filas",
            )
            if sys.platform == "win32":
                os.startfile(output_path)
            else:
                subprocess.run(["open", output_path], check=False)
        except Exception as exc:
            self._set_status(f"Error: {exc}")
            messagebox.showerror("Error", str(exc))

    def _set_status(self, message: str) -> None:
        self._status_var.set(message)

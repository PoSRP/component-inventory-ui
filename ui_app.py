#!/usr/bin/env python3
"""Desktop browse/search UI for component-inventory, built on Tkinter."""
import subprocess
import tkinter as tk
from tkinter import ttk

from inventory import ROOT, load_components, matches

COLUMNS = ("mpn", "manufacturer", "category", "package", "quantity", "location", "description")
HEADINGS = ("MPN", "Manufacturer", "Category", "Package", "Qty", "Location", "Description")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Component Inventory")
        self.geometry("1100x650")

        self.components = []
        self._build_widgets()
        self.reload()

    def _build_widgets(self):
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")

        ttk.Label(top, text="Search:").pack(side="left")
        self.query_var = tk.StringVar()
        self.query_var.trace_add("write", lambda *_: self.refresh_list())
        ttk.Entry(top, textvariable=self.query_var, width=30).pack(side="left", padx=(4, 12))

        ttk.Label(top, text="Category:").pack(side="left")
        self.category_var = tk.StringVar(value="")
        self.category_combo = ttk.Combobox(top, textvariable=self.category_var, width=22, state="readonly")
        self.category_combo.pack(side="left", padx=(4, 12))
        self.category_combo.bind("<<ComboboxSelected>>", lambda *_: self.refresh_list())

        ttk.Label(top, text="Tag:").pack(side="left")
        self.tag_var = tk.StringVar(value="")
        self.tag_combo = ttk.Combobox(top, textvariable=self.tag_var, width=16, state="readonly")
        self.tag_combo.pack(side="left", padx=(4, 12))
        self.tag_combo.bind("<<ComboboxSelected>>", lambda *_: self.refresh_list())

        ttk.Button(top, text="Refresh", command=self.reload).pack(side="right")

        hint = ttk.Label(
            self,
            text='Search syntax: word  "exact phrase"  wo*d/wo?d wildcards  -exclude  '
                 "field:value (category/tag/mfr/pkg)",
            foreground="#888888",
            padding=(8, 0, 8, 4),
        )
        hint.pack(fill="x")

        body = ttk.Panedwindow(self, orient="vertical")
        body.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        list_frame = ttk.Frame(body)
        self.tree = ttk.Treeview(list_frame, columns=COLUMNS, show="headings", selectmode="browse")
        for col, heading in zip(COLUMNS, HEADINGS):
            self.tree.heading(col, text=heading, command=lambda c=col: self.sort_by(c))
            self.tree.column(col, width=120 if col != "description" else 260, anchor="w")
        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", lambda *_: self.show_detail())
        body.add(list_frame, weight=3)

        detail_frame = ttk.Frame(body, padding=8)
        self.detail_text = tk.Text(detail_frame, wrap="word", state="disabled", height=12)
        self.detail_text.pack(side="left", fill="both", expand=True)
        self.open_datasheet_btn = ttk.Button(detail_frame, text="Open datasheet", command=self.open_datasheet, state="disabled")
        self.open_datasheet_btn.pack(side="right", anchor="n", padx=(8, 0))
        body.add(detail_frame, weight=2)

        self._sort_col = None
        self._sort_reverse = False

    def reload(self):
        self.components = list(load_components())
        categories = sorted({c.get("category", "") for c in self.components})
        tags = sorted({t for c in self.components for t in c.get("tags", [])})
        self.category_combo["values"] = [""] + categories
        self.tag_combo["values"] = [""] + tags
        self.refresh_list()

    def refresh_list(self):
        query = self.query_var.get().strip()
        category = self.category_var.get().strip()
        tag = self.tag_var.get().strip()

        self.tree.delete(*self.tree.get_children())
        for comp in self.components:
            if not matches(comp, query=query or None, category=category or None, tag=tag or None):
                continue
            values = [str(comp.get(col, "")) for col in COLUMNS]
            self.tree.insert("", "end", iid=str(comp["_path"]), values=values)
        self.show_detail()

    def sort_by(self, col):
        reverse = self._sort_col == col and not self._sort_reverse
        self._sort_col, self._sort_reverse = col, reverse
        rows = [(self.tree.set(iid, col), iid) for iid in self.tree.get_children("")]
        rows.sort(key=lambda r: r[0].lower(), reverse=reverse)
        for index, (_, iid) in enumerate(rows):
            self.tree.move(iid, "", index)

    def _selected_component(self):
        selection = self.tree.selection()
        if not selection:
            return None
        path = selection[0]
        return next((c for c in self.components if str(c["_path"]) == path), None)

    def show_detail(self):
        comp = self._selected_component()
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")

        if comp is None:
            self.open_datasheet_btn.configure(state="disabled")
        else:
            lines = []
            for key, value in comp.items():
                if key in ("_path", "specs"):
                    continue
                lines.append(f"{key}: {value}")
            if comp.get("specs"):
                lines.append("")
                lines.append("[specs]")
                for key, value in comp["specs"].items():
                    lines.append(f"  {key}: {value}")
            self.detail_text.insert("1.0", "\n".join(lines))

            datasheet = comp.get("datasheet")
            self._datasheet_path = (ROOT / comp["_path"]).parent / datasheet if datasheet else None
            has_local_file = bool(datasheet) and self._datasheet_path and self._datasheet_path.exists()
            self.open_datasheet_btn.configure(state="normal" if has_local_file else "disabled")

        self.detail_text.configure(state="disabled")

    def open_datasheet(self):
        if getattr(self, "_datasheet_path", None):
            subprocess.Popen(["xdg-open", str(self._datasheet_path)])


if __name__ == "__main__":
    App().mainloop()

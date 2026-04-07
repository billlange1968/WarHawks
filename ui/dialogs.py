"""Dialog stubs for War Hawks.

Examples: trade proposals, game setup, confirmations.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class SimpleMessageDialog(tk.Toplevel):
    def __init__(self, master: tk.Misc | None, title: str, message: str) -> None:
        super().__init__(master)
        self.title(title)

        ttk.Label(self, text=message, wraplength=300).pack(padx=12, pady=12)
        ttk.Button(self, text="OK", command=self.destroy).pack(pady=(0, 12))

        self.transient(master)
        self.grab_set()

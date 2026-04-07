"""Placeholder panels for resources and details.

These will later be wired to the game state.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class ResourcesPanel(ttk.Frame):
    def __init__(self, master: tk.Misc | None = None) -> None:
        super().__init__(master)
        ttk.Label(self, text="[Resources Panel]").pack(anchor=tk.NW, padx=4, pady=4)


class DetailsPanel(ttk.Frame):
    def __init__(self, master: tk.Misc | None = None) -> None:
        super().__init__(master)
        ttk.Label(self, text="[Details Panel]").pack(anchor=tk.NW, padx=4, pady=4)

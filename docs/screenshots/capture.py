"""Capture screenshots of the War Hawks application for documentation."""

import sys
import os

# Ensure the project root is on the path.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import tkinter as tk
from PIL import ImageGrab

from core.sample_maps import create_demo_game_state
from core.rules import GameState
from ui.board_view import BoardView
from ui.main_window import MainWindow


OUT_DIR = os.path.dirname(__file__)


def _capture_window(root: tk.Tk, path: str) -> None:
    root.update_idletasks()
    root.update()
    x = root.winfo_rootx()
    y = root.winfo_rooty()
    w = root.winfo_width()
    h = root.winfo_height()
    img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
    img.save(path)
    print(f"Saved: {path}")


def capture_main_window() -> None:
    win = MainWindow()
    win.update_idletasks()
    win.update()

    def _take_and_quit() -> None:
        _capture_window(win, os.path.join(OUT_DIR, "main_window.png"))
        win.destroy()

    win.after(800, _take_and_quit)
    win.mainloop()


def capture_after_end_turn() -> None:
    win = MainWindow()
    win.update_idletasks()
    win.update()

    def _end_turn_and_capture() -> None:
        win._on_end_turn()
        win.update_idletasks()
        win.update()
        win.after(300, _take_and_quit)

    def _take_and_quit() -> None:
        _capture_window(win, os.path.join(OUT_DIR, "after_end_turn.png"))
        win.destroy()

    win.after(800, _end_turn_and_capture)
    win.mainloop()


if __name__ == "__main__":
    capture_main_window()
    capture_after_end_turn()

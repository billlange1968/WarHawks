"""Save/load helpers using JSON.

The actual schema may evolve as GameState is fleshed out.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def save_game(state_data: Dict[str, Any], path: str | Path) -> None:
    """Save a serializable game state dict to JSON."""

    p = Path(path)
    p.write_text(json.dumps(state_data, indent=2), encoding="utf-8")


def load_game(path: str | Path) -> Dict[str, Any]:
    """Load a game state dict from JSON."""

    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8"))

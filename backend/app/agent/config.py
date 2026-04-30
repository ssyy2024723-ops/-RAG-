from __future__ import annotations

from pathlib import Path

_STORAGE_ROOT = Path(__file__).resolve().parents[2] / "storage"
DEFAULT_CHECKPOINT_PATH = str(_STORAGE_ROOT / "checkpoints.db")

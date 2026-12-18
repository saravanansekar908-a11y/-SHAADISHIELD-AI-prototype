"""CLI wrapper to seed ShaadiShield AI demo data idempotently."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.database.seed import run_seed  # noqa: E402

if __name__ == "__main__":
    run_seed()

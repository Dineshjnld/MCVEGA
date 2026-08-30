import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.main import service


if __name__ == "__main__":
    rows = service.base_transactions
    print(f"Seeded {len(rows):,} synthetic transactions")
    print(service.twin.summary())

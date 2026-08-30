import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.main import service


if __name__ == "__main__":
    service.detector.fit(service.base_transactions)
    print(f"Trained {service.detector.version} on {len(service.base_transactions):,} synthetic transactions")

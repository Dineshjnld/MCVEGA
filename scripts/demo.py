import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.main import service


if __name__ == "__main__":
    campaign = service.campaign("AGENT_INTENT_DRIFT_001", 3)
    print(json.dumps({"campaign_id": campaign["campaign_id"], "title": campaign["title"], "evolution": campaign["evolution"], "evaluation": campaign["evaluation"]}, indent=2))

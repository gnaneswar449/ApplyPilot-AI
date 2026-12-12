import json
from pathlib import Path


def test_vercel_agent_cycle_has_daily_schedule_and_hobby_duration():
    config = json.loads((Path(__file__).parents[1] / "vercel.json").read_text())

    assert config["functions"]["index.py"]["maxDuration"] == 300
    assert config["crons"] == [
        {"path": "/api/v1/automation/agent-cycle", "schedule": "0 3 * * *"}
    ]

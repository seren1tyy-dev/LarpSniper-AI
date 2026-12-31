import json
from datetime import datetime, timezone
from pathlib import Path


class PaperBroker:
    def __init__(self, settings):
        self.settings = settings
        self.balance_sol = settings.paper_starting_balance_sol
        self.journal = Path(settings.journal_path)

    def record_candidate(self, mint: str, reason: str, accepted: bool) -> None:
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        event = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "mode": "paper",
            "event": "candidate",
            "mint": mint,
            "accepted": accepted,
            "reason": reason,
        }
        with self.journal.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, separators=(",", ":")) + "\n")

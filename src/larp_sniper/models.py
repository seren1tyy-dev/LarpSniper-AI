from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field


class TokenLaunch(BaseModel):
    model_config = ConfigDict(extra="ignore")

    mint: str = Field(min_length=32, max_length=64)
    name: str = ""
    symbol: str = ""
    creator: str = ""
    uri: str = ""
    market_cap_sol: float | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TradeObservation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    mint: str
    tx_type: str = ""
    sol_amount: float | None = None
    token_amount: float | None = None
    trader: str = ""
    market_cap_sol: float | None = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CandidateStats(BaseModel):
    mint: str
    buys: int = 0
    buy_volume_sol: float = 0.0
    creator_holding_pct: float | None = None
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_price_market_cap_sol: float | None = None

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    pumpportal_ws_url: str = "wss://pumpportal.fun/api/data"
    solana_rpc_url: str = "https://api.mainnet-beta.solana.com"
    onchain_snapshot_max_age_seconds: float = Field(default=15.0, gt=0, le=120)
    onchain_rpc_timeout_seconds: float = Field(default=5.0, gt=0, le=30)
    sniper_max_token_age_seconds: int = Field(default=90, ge=1, le=3600)
    sniper_min_buys: int = Field(default=3, ge=1)
    sniper_min_buy_sol: float = Field(default=0.5, ge=0)
    sniper_max_creator_holding_pct: float = Field(default=10.0, ge=0, le=100)
    sniper_max_top10_holding_pct: float = Field(default=80.0, ge=0, le=100)
    sniper_min_score: float = Field(default=55.0, ge=0, le=100)
    risk_max_trade_sol: float = Field(default=0.5, gt=0, le=0.5)
    risk_max_open_positions: int = Field(default=2, ge=1)
    risk_daily_loss_limit_sol: float = Field(default=0.10, gt=0, le=0.10)
    risk_cooldown_seconds: float = Field(default=30, ge=0)
    paper_take_profit_pct: float = Field(default=35, gt=0, le=1000)
    paper_stop_loss_pct: float = Field(default=20, gt=0, le=100)
    paper_trailing_stop_pct: float = Field(default=15, gt=0, le=100)
    paper_max_hold_seconds: int = Field(default=900, ge=1)
    paper_slippage_bps: int = Field(default=150, ge=0, le=5000)
    paper_fee_bps: int = Field(default=100, ge=0, le=2000)
    paper_starting_balance_sol: float = Field(default=1.0, gt=0)
    journal_path: str = "data/events.jsonl"
    dashboard_refresh_ms: int = Field(default=1000, ge=250, le=10000)

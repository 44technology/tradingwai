from dataclasses import dataclass
import os


@dataclass
class Settings:
    # Trading
    SYMBOL: str = os.getenv("SYMBOL", "btcusdt")
    MAX_RISK_PER_TRADE: float = float(os.getenv("MAX_RISK_PER_TRADE", "0.005"))  # 0.5%
    MAX_DAILY_LOSS: float = float(os.getenv("MAX_DAILY_LOSS", "0.03"))  # 3%

    # Exchange
    BINANCE_WS_URL: str = os.getenv(
        "BINANCE_WS_URL",
        "wss://fstream.binance.com/stream",
    )

    # Infra
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # Data collection
    DATASET_PATH: str = os.getenv(
        "DATASET_PATH",
        os.path.join(os.getcwd(), "data", "state_log.csv"),
    )
    TRADELOG_PATH: str = os.getenv(
        "TRADELOG_PATH",
        os.path.join(os.getcwd(), "data", "trade_log.csv"),
    )



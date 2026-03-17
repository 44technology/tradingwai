"""
Phase 3: Offline labeling + LightGBM training pipeline.

Girdi:
- state_log.csv (Settings.DATASET_PATH)

Adımlar:
- state_log'u oku (pandas)
- her satır için, aynı sembolde ts+30s sonrasındaki ilk mid_price ile future_return_30s hesapla
- basit bir binary label oluştur (up / down / flat hariç)
- LightGBM ile model eğit
- modeli diske kaydet (models/probability_lgbm.txt)
"""

import os
from dataclasses import dataclass

import lightgbm as lgb
import numpy as np
import pandas as pd

from backend.core.config import Settings


LABEL_HORIZON_SEC = 30.0


@dataclass
class TrainConfig:
    horizon_sec: float = LABEL_HORIZON_SEC
    up_threshold: float = 0.0005
    down_threshold: float = -0.0005
    valid_frac: float = 0.2


def load_state_df(settings: Settings) -> pd.DataFrame:
    path = settings.DATASET_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"State dataset not found at {path}")

    df = pd.read_csv(path)
    # ensure sorted by symbol, ts
    df = df.sort_values(["symbol", "ts"]).reset_index(drop=True)
    return df


def add_future_return_labels(df: pd.DataFrame, cfg: TrainConfig) -> pd.DataFrame:
    # We will use a self-merge (asof) per symbol to find mid_price at ts + horizon
    labeled_parts = []
    for symbol, g in df.groupby("symbol"):
        g = g.copy()
        g["ts_future"] = g["ts"] + cfg.horizon_sec

        future = g[["ts", "mid_price"]].rename(
            columns={"ts": "ts_future_match", "mid_price": "mid_price_future"}
        )

        merged = pd.merge_asof(
            g.sort_values("ts_future"),
            future.sort_values("ts_future_match"),
            left_on="ts_future",
            right_on="ts_future_match",
            direction="forward",
            tolerance=cfg.horizon_sec * 2,  # simple safeguard
        )

        # compute future return
        merged["future_return"] = (merged["mid_price_future"] - merged["mid_price"]) / merged[
            "mid_price"
        ]

        labeled_parts.append(merged)

    out = pd.concat(labeled_parts, ignore_index=True)

    # drop rows where we couldn't find a future price
    out = out.dropna(subset=["future_return"])

    # binary labels (up / down); flat bölgeyi at
    out["label_up"] = (out["future_return"] >= cfg.up_threshold).astype(int)
    out["label_down"] = (out["future_return"] <= cfg.down_threshold).astype(int)

    # filter out ambiguous (flat) samples
    mask = (out["label_up"] == 1) | (out["label_down"] == 1)
    out = out[mask].reset_index(drop=True)

    return out


def train_lightgbm(df: pd.DataFrame, cfg: TrainConfig, settings: Settings) -> None:
    feature_cols = [
        "orderbook_imbalance",
        "volume_delta_5s",
        "liquidity_distance",
        "absorption_score",
        "momentum_decay",
        "zones_count",
    ]

    # encode volatility_regime as simple integers
    vol_map = {"low": 0, "medium": 1, "high": 2}
    df["volatility_regime_enc"] = df["volatility_regime"].map(vol_map).fillna(0).astype(int)
    feature_cols.append("volatility_regime_enc")

    X = df[feature_cols].values
    y = df["label_up"].values  # model: P(move_up | state)

    # train / valid split
    n = len(df)
    n_valid = int(n * cfg.valid_frac)
    X_train, X_valid = X[:-n_valid], X[-n_valid:]
    y_train, y_valid = y[:-n_valid], y[-n_valid:]

    train_set = lgb.Dataset(X_train, label=y_train)
    valid_set = lgb.Dataset(X_valid, label=y_valid, reference=train_set)

    params = {
        "objective": "binary",
        "metric": "auc",
        "learning_rate": 0.05,
        "num_leaves": 64,
        "feature_fraction": 0.8,
        "bagging_fraction": 0.8,
        "bagging_freq": 5,
        "verbose": -1,
    }

    model = lgb.train(
        params,
        train_set,
        num_boost_round=500,
        valid_sets=[train_set, valid_set],
        valid_names=["train", "valid"],
        early_stopping_rounds=50,
    )

    os.makedirs("models", exist_ok=True)
    model_path = os.path.join("models", "probability_lgbm.txt")
    model.save_model(model_path)
    print(f"Model saved to {model_path}")


def main() -> None:
    settings = Settings()
    cfg = TrainConfig()

    print("Loading state dataset...")
    df = load_state_df(settings)
    print(f"Loaded {len(df)} rows from {settings.DATASET_PATH}")

    print("Adding future return labels...")
    df_labeled = add_future_return_labels(df, cfg)
    print(f"Labeled samples: {len(df_labeled)}")

    if len(df_labeled) < 1000:
        print("Warning: very few labeled samples, training may be unstable.")

    print("Training LightGBM model...")
    train_lightgbm(df_labeled, cfg, settings)


if __name__ == "__main__":
    main()


"""
Simple offline analysis of collected datasets.

Usage (from project root, with venv active):

    python -m backend.analytics.analyze_dataset

It will:
- Load state_log.csv and trade_log.csv
- Print basic stats (row counts, time span, feature distributions)
- Optionally save a few PNG plots into analytics_outputs/
"""

import os
from dataclasses import dataclass
from typing import Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from backend.core.config import Settings


@dataclass
class AnalysisConfig:
    max_rows: int = 500_000  # to avoid loading gigantic files
    output_dir: str = "analytics_outputs"


def load_state_df(settings: Settings, cfg: AnalysisConfig) -> Optional[pd.DataFrame]:
    path = settings.DATASET_PATH
    if not os.path.exists(path):
        print(f"State dataset not found at {path}")
        return None
    df = pd.read_csv(path, nrows=cfg.max_rows)
    df = df.sort_values(["symbol", "ts"]).reset_index(drop=True)
    return df


def load_trade_df(settings: Settings, cfg: AnalysisConfig) -> Optional[pd.DataFrame]:
    path = settings.TRADELOG_PATH
    if not os.path.exists(path):
        print(f"Trade dataset not found at {path}")
        return None
    df = pd.read_csv(path, nrows=cfg.max_rows)
    df = df.sort_values(["symbol", "ts"]).reset_index(drop=True)
    return df


def print_basic_stats(state_df: Optional[pd.DataFrame], trade_df: Optional[pd.DataFrame]) -> None:
    print("=== BASIC DATASET STATS ===")
    if state_df is not None:
        print(f"State rows: {len(state_df)}")
        if len(state_df) > 0:
            print(
                f"State time span: {state_df['ts'].min():.0f} -> "
                f"{state_df['ts'].max():.0f} (Δ={state_df['ts'].max() - state_df['ts'].min():.1f}s)"
            )
            print("State symbols:", state_df["symbol"].unique())
    else:
        print("No state data.")

    if trade_df is not None:
        print(f"Trade rows: {len(trade_df)}")
        if len(trade_df) > 0:
            print(
                f"Trade time span: {trade_df['ts'].min():.0f} -> "
                f"{trade_df['ts'].max():.0f} (Δ={trade_df['ts'].max() - trade_df['ts'].min():.1f}s)"
            )
            print("Trade symbols:", trade_df["symbol"].unique())
    else:
        print("No trade data.")


def plot_histogram(
    series: pd.Series,
    title: str,
    path: str,
    bins: int = 50,
) -> None:
    if len(series) == 0:
        return
    plt.figure(figsize=(8, 4))
    plt.hist(series.values, bins=bins, edgecolor="black")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(path)
    plt.close()


def run_analysis(state_df: Optional[pd.DataFrame], trade_df: Optional[pd.DataFrame], cfg: AnalysisConfig) -> None:
    os.makedirs(cfg.output_dir, exist_ok=True)

    if state_df is not None and len(state_df) > 0:
        # Feature distributions
        plot_histogram(
            state_df["orderbook_imbalance"].clip(-1, 1),
            "Orderbook Imbalance Distribution (clipped)",
            os.path.join(cfg.output_dir, "hist_orderbook_imbalance.png"),
        )
        plot_histogram(
            state_df["volume_delta_5s"].clip(-1000, 1000),
            "Volume Delta 5s Distribution (clipped)",
            os.path.join(cfg.output_dir, "hist_volume_delta_5s.png"),
        )

        # Volatility regime counts
        counts = state_df["volatility_regime"].value_counts()
        plt.figure(figsize=(5, 4))
        counts.plot(kind="bar")
        plt.title("Volatility Regime Counts")
        plt.tight_layout()
        plt.savefig(os.path.join(cfg.output_dir, "bar_volatility_regime.png"))
        plt.close()

    if trade_df is not None and len(trade_df) > 0:
        # EV distribution at trade times
        if "ev" in trade_df.columns:
            plot_histogram(
                trade_df["ev"].clip(-5, 5),
                "Trade EV Distribution (clipped)",
                os.path.join(cfg.output_dir, "hist_trade_ev.png"),
            )

        # Trades over time (simple scatter)
        plt.figure(figsize=(8, 4))
        plt.scatter(trade_df["ts"], trade_df["mid_price"], s=5, alpha=0.6)
        plt.title("Trades Over Time (mid_price vs ts)")
        plt.tight_layout()
        plt.savefig(os.path.join(cfg.output_dir, "scatter_trades_time_price.png"))
        plt.close()


def main() -> None:
    settings = Settings()
    cfg = AnalysisConfig()

    state_df = load_state_df(settings, cfg)
    trade_df = load_trade_df(settings, cfg)

    print_basic_stats(state_df, trade_df)
    run_analysis(state_df, trade_df, cfg)
    print(f"Analysis complete. Plots (if any) saved to '{cfg.output_dir}/'.")


if __name__ == "__main__":
    main()


import os
import sys
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
import pandas as pd
import streamlit as st

# Ensure project root is on sys.path so that 'backend' package can be imported
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.config import Settings


@st.cache_data
def load_csv(path: str) -> Optional[pd.DataFrame]:
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path)
    if "ts" in df.columns:
        df = df.sort_values("ts")
    return df


def main() -> None:
    st.set_page_config(page_title="Quant Bot Dashboard", layout="wide")
    st.markdown(
        "<h2 style='text-align: center; margin-bottom: 0;'>AI-backed Quant Bot Dashboard</h2>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='text-align: center; color: #888;'>Liquidity & order-flow based, probability-driven trading system</p>",
        unsafe_allow_html=True,
    )

    settings = Settings()
    state_path = settings.DATASET_PATH
    trade_path = settings.TRADELOG_PATH

    st.sidebar.header("Data Sources & Status")
    st.sidebar.text(f"State log:\n{state_path}")
    st.sidebar.text(f"Trade log:\n{trade_path}")

    state_df = load_csv(state_path)
    trade_df = load_csv(trade_path)

    # High-level metrics
    m1, m2, m3 = st.columns(3)
    with m1:
        rows = 0 if state_df is None else len(state_df)
        st.metric("State rows collected", f"{rows:,}")
    with m2:
        trades = 0 if trade_df is None else len(trade_df)
        st.metric("Trades logged", f"{trades:,}")
    with m3:
        symbol = state_df["symbol"].iloc[-1] if state_df is not None and len(state_df) > 0 else settings.SYMBOL
        st.metric("Current symbol", symbol.upper())

    tab_state, tab_trades, tab_sim = st.tabs(
        ["🧠 Market State", "🧾 Trades", "📈 Capital Simulation"]
    )

    with tab_state:
        st.subheader("Market State & Features")
        if state_df is None or state_df.empty:
            st.info("No state data found yet. Let the bot run to collect data.")
        else:
            st.caption("Latest 100 rows")
            st.dataframe(state_df.tail(100), use_container_width=True, height=300)

            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Orderbook Imbalance Over Time**")
                st.line_chart(state_df[["ts", "orderbook_imbalance"]].set_index("ts"))
            with c2:
                st.markdown("**Volume Delta (5s) Over Time**")
                st.line_chart(state_df[["ts", "volume_delta_5s"]].set_index("ts"))

            st.markdown("**Volatility Regime Distribution**")
            st.bar_chart(state_df["volatility_regime"].value_counts())

    with tab_trades:
        st.subheader("Executed Trade Attempts")
        if trade_df is None or trade_df.empty:
            st.info("No trades logged yet.")
        else:
            st.caption("Latest 100 trades")
            st.dataframe(trade_df.tail(100), use_container_width=True, height=300)

            c1, c2 = st.columns(2)
            if "mid_price" in trade_df.columns:
                with c1:
                    st.markdown("**Trades on Mid Price**")
                    trades_price = trade_df[["ts", "mid_price"]].set_index("ts")
                    st.line_chart(trades_price)

            if "ev" in trade_df.columns:
                with c2:
                    st.markdown("**Trade EV Distribution**")
                    st.bar_chart(trade_df["ev"])

    with tab_sim:
        st.subheader("Capital Growth Simulation (Monte Carlo)")
        st.caption(
            "Bu bölüm GERÇEK emirlerini değil, seçtiğin winrate / risk / R:R ile olası sermaye yolculuklarını simüle eder. "
            "Yani bu bir risk/olasılık simülasyonudur, kâr garantisi değildir."
        )

        col_left, col_right = st.columns(2)
        with col_left:
            start_balance = st.number_input(
                "Starting balance (USD)",
                value=100.0,
                min_value=10.0,
                step=10.0,
                help="Simülasyona kaç USD ile başladığını varsayıyoruz.",
            )
            risk_per_trade_pct = st.slider(
                "Risk per trade (% of equity)",
                min_value=0.25,
                max_value=20.0,
                value=1.0,
                step=0.25,
                help="Her işlemde sermayenin en fazla ne kadarını kaybetmeyi göze alıyorsun? (Örn: %1 = düşük, %10+ = kumar)",
            )
            winrate = st.slider(
                "Win rate (%)",
                min_value=30,
                max_value=80,
                value=55,
                step=1,
                help="Uzun vadeli kazanma oranı varsayımın. %50 üstü küçük bir edge demektir.",
            )
        with col_right:
            rr = st.slider(
                "Reward / Risk (R multiple)",
                min_value=0.5,
                max_value=5.0,
                value=2.0,
                step=0.5,
                help="Kazandığında ortalama kaç R alıyorsun? Örn: 2R = 1 birim riskleyip 2 birim kazanmak.",
            )
            n_trades = st.slider(
                "Number of trades",
                min_value=50,
                max_value=2000,
                value=300,
                step=50,
                help="Kaç işlem boyunca bu davranışın sürdüğünü varsayalım.",
            )
            n_paths = st.slider(
                "Monte Carlo paths",
                min_value=50,
                max_value=2000,
                value=200,
                step=50,
                help="Kaç farklı olası gelecek senaryosu simüle edelim? Ne kadar çok, o kadar istatistiksel olarak anlamlı.",
            )

        if st.button("Run Simulation", type="primary"):
            eq_paths, ruin_prob, multi_prob = simulate_equity_paths(
                start_balance=start_balance,
                risk_pct=risk_per_trade_pct / 100.0,
                winrate=winrate / 100.0,
                rr=rr,
                n_trades=n_trades,
                n_paths=n_paths,
                multi_target=80.0,  # 100 -> 8000 = 80x
            )

            st.markdown("**Sample equity paths**")
            sample_df = pd.DataFrame(eq_paths[: min(20, len(eq_paths))]).T
            sample_df.index.name = "trade_idx"
            st.line_chart(sample_df)

            c1, c2 = st.columns(2)
            with c1:
                st.metric(
                    "Ruin probability (equity → ~0)",
                    f"{ruin_prob * 100:.1f}%",
                    help="Bu risk ayarlarıyla, 100$'ın neredeyse sıfırlanma olasılığı.",
                )
            with c2:
                st.metric(
                    "≥80x growth probability",
                    f"{multi_prob * 100:.3f}%",
                    help="100$ → 8000$ ve üzeri seviyelere çıkma olasılığı (çok agresif ve nadir senaryolar).",
                )

            st.info(
                "Yorumlama önerisi: Eğer ruin (hesabın patlaması) ihtimali çok yüksek ve 80x olasılığı çok düşük çıkıyorsa, "
                "internette gördüğün '100 → 8000' hikâyelerinin ne kadar istisna olduğunu daha net görebilirsin."
            )


def simulate_equity_paths(
    start_balance: float,
    risk_pct: float,
    winrate: float,
    rr: float,
    n_trades: int,
    n_paths: int,
    multi_target: float,
) -> Tuple[np.ndarray, float, float]:
    """
    Simple Monte Carlo:
    - Her trade'de equity * risk_pct kadar risk
    - Kazanılırsa: +risk * rr
    - Kaybedilirse: -risk
    """
    paths = np.zeros((n_paths, n_trades + 1), dtype=float)
    paths[:, 0] = start_balance

    for p in range(n_paths):
        equity = start_balance
        for t in range(1, n_trades + 1):
            if equity <= 0:
                paths[p, t] = 0.0
                continue
            risk_amount = equity * risk_pct
            win = np.random.rand() < winrate
            if win:
                equity += risk_amount * rr
            else:
                equity -= risk_amount
            paths[p, t] = max(equity, 0.0)

    final = paths[:, -1]
    ruin_prob = float(np.mean(final <= start_balance * 0.01))
    multi_prob = float(np.mean(final >= start_balance * multi_target))
    return paths, ruin_prob, multi_prob


if __name__ == "__main__":
    main()


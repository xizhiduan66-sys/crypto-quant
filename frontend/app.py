from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from crypto_quant.common.config import load_yaml  # noqa: E402
from crypto_quant.data.paths import clean_klines_path, factor_summary_path, features_path, quality_path  # noqa: E402
from crypto_quant.data.storage import read_table  # noqa: E402
from crypto_quant.strategy.backtest import BacktestConfig, run_threshold_backtest  # noqa: E402
from crypto_quant.factor.registry import enabled_factor_columns, expand_factor_instances, factor_library_rows  # noqa: E402
from crypto_quant.factor.thresholds import factor_threshold_path  # noqa: E402

st.set_page_config(page_title="BTCUSDT 量化研究台", page_icon="₿", layout="wide")

CSS = """
<style>
:root {
  --app-bg: #F4F6F8;
  --panel: #FFFFFF;
  --panel-soft: #F8FAFC;
  --line: #DCE3EA;
  --line-strong: #CBD5E1;
  --text: #18202B;
  --muted: #64748B;
  --green: #0EAD69;
  --red: #E5484D;
  --blue: #2563EB;
  --orange: #F7931A;
}
.stApp {
  background:
    radial-gradient(circle at 8% 0%, rgba(247,147,26,.12), transparent 28%),
    linear-gradient(180deg, #FAFBFC 0%, var(--app-bg) 52%, #EEF2F6 100%);
  color: var(--text);
}
html, body, [class*="css"] {
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
}
.block-container {
  max-width: 1480px;
  padding-top: 1.2rem;
  padding-bottom: 2rem;
}
#MainMenu, footer { visibility: hidden; }
[data-testid="stHeader"] { background: rgba(250,251,252,.82); backdrop-filter: blur(10px); }
[data-testid="stSidebar"] { display: none; }
[data-testid="stSidebar"] * { color: var(--text); }
[data-testid="stSidebar"] [role="radiogroup"] label {
  border-radius: 12px;
  padding: 8px 10px;
  margin: 4px 0;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #F1F5F9; }
h1, h2, h3 {
  color: var(--text);
  letter-spacing: -0.035em;
  font-weight: 750;
}
.stMarkdown p, label, .stSelectbox label, .stNumberInput label, .stTextInput label, .stSlider label {
  color: var(--muted) !important;
  font-size: .9rem;
}
div[data-testid="stMetric"] {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 12px 14px;
  min-height: 74px;
  box-shadow: 0 10px 28px rgba(15, 23, 42, .055);
}
[data-testid="stMetricLabel"] { color: var(--muted); font-size: .78rem; line-height: 1.1; white-space: nowrap; }
[data-testid="stMetricValue"] {
  color: var(--text);
  font-family: "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace;
  font-size: 1.05rem;
  line-height: 1.15;
  font-weight: 750;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.stButton>button {
  background: linear-gradient(135deg, #F7931A 0%, #E87700 100%);
  color: white;
  border: 0;
  border-radius: 12px;
  height: 42px;
  font-weight: 750;
  box-shadow: 0 12px 22px rgba(247, 147, 26, .22);
}
.stButton>button:hover {
  background: linear-gradient(135deg, #FFAA3D 0%, #F7931A 100%);
  color: white;
  border: 0;
}
[data-testid="stDataFrame"] {
  border: 1px solid var(--line);
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 10px 28px rgba(15, 23, 42, .04);
}
.stSelectbox div[data-baseweb="select"], .stTextInput input, .stNumberInput input {
  background: #FFFFFF;
  border-color: var(--line) !important;
  border-radius: 12px;
}
.top-card {
  background: rgba(255,255,255,.88);
  border: 1px solid var(--line);
  border-radius: 22px;
  padding: 20px 24px;
  margin-bottom: 18px;
  box-shadow: 0 18px 50px rgba(15, 23, 42, .07);
}
.top-title { font-size: 30px; font-weight: 800; letter-spacing: -0.045em; color: var(--text); line-height: 1.1; }
.top-sub { color: var(--muted); margin-top: 7px; font-size: 14px; }
.status-chip {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 7px 11px;
  background: #FFFFFF;
  color: var(--muted);
  font-size: 13px;
  margin-left: 8px;
}
.status-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--green); display: inline-block; }
.section-kicker { color: var(--orange); font-size: 12px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; margin-bottom: -6px; }
.section-title { color: var(--text); font-size: 24px; font-weight: 800; letter-spacing: -0.035em; margin: 0 0 4px 0; }
.section-desc { color: var(--muted); font-size: 14px; margin-bottom: 16px; }
.sidebar-brand {
  border: 1px solid var(--line);
  background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
  border-radius: 18px;
  padding: 16px 14px;
  margin-bottom: 18px;
}
.sidebar-brand-title { font-weight: 850; letter-spacing: -0.04em; font-size: 19px; color: var(--text); }
.sidebar-brand-sub { color: var(--muted); font-size: 12px; margin-top: 5px; }
hr { border-color: var(--line); }
.global-nav {
  position: sticky;
  top: 0;
  z-index: 999;
  display:flex;
  align-items:center;
  justify-content:space-between;
  gap:10px;
  margin: -8px 0 10px 0;
  padding: 7px 10px;
  background: rgba(255,255,255,.94);
  border: 1px solid var(--line);
  border-radius: 14px;
  box-shadow: 0 8px 24px rgba(15,23,42,.055);
  backdrop-filter: blur(10px);
}
.global-nav-brand { font-size: 12px; color: var(--muted); font-weight: 750; letter-spacing: .02em; white-space: nowrap; }
div[data-testid="stSegmentedControl"] { margin-top: -2px; margin-bottom: 4px; }
div[data-testid="stSegmentedControl"] button {
  min-height: 30px !important;
  padding: 4px 12px !important;
  border-radius: 999px !important;
  font-size: 13px !important;
}
div[role="radiogroup"] { gap: 6px; }
div[role="radiogroup"] label {
  background: #FFFFFF;
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 5px 10px;
  min-height: 30px;
  font-size: 13px;
}
div[role="radiogroup"] label:hover { background: #FFF7ED; border-color: #FDBA74; }
.strategy-panel-title {
  color: var(--text);
  font-size: 18px;
  font-weight: 850;
  letter-spacing: -0.035em;
  margin: 2px 0 10px 0;
}

</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

PLOT_TEMPLATE = dict(
    layout=dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#18202B", family="PingFang SC, Microsoft YaHei, sans-serif"),
        xaxis=dict(gridcolor="#E5EAF0", zerolinecolor="#E5EAF0", linecolor="#CBD5E1"),
        yaxis=dict(gridcolor="#E5EAF0", zerolinecolor="#E5EAF0", linecolor="#CBD5E1"),
        margin=dict(l=24, r=24, t=48, b=24),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
)


QUALITY_COLUMNS = {
    "symbol": "标的",
    "interval": "周期",
    "start_time": "开始时间",
    "end_time": "结束时间",
    "rows": "行数",
    "expected_rows": "理论行数",
    "missing_rows": "缺失K线",
    "duplicate_rows": "重复K线",
    "invalid_rows": "异常行",
    "missing_ratio": "缺失比例",
    "status": "状态",
}

FACTOR_COLUMNS = {
    "factor": "因子",
    "interval": "周期",
    "horizon": "预测周期",
    "pearson_ic": "Pearson IC",
    "spearman_ic": "Spearman IC",
    "monthly_ic_mean": "月度IC均值",
    "monthly_ic_std": "月度IC标准差",
    "icir": "ICIR",
    "positive_month_ratio": "IC为正月份占比",
    "q_low_return": "低分位收益",
    "q_high_return": "高分位收益",
    "q_high_minus_low": "高低分位差",
    "sample_size": "样本数",
}

TRADE_COLUMNS = {
    "trade_id": "交易ID",
    "symbol": "标的",
    "side": "方向",
    "signal_time": "信号时间",
    "entry_time": "开仓时间",
    "entry_price": "开仓价",
    "exit_time": "平仓时间",
    "exit_price": "平仓价",
    "leverage": "杠杆",
    "gross_pnl": "毛收益",
    "fee": "手续费",
    "slippage_cost": "滑点成本",
    "wear_cost": "额外成本",
    "net_pnl": "净收益",
    "return_pct": "收益率",
    "holding_bars": "持仓K线数",
    "exit_reason": "退出原因",
}

RUN_COLUMNS = {
    "run_id": "回测ID",
    "total_return": "总收益",
    "annual_return": "年化收益",
    "monthly_return": "月化收益",
    "sharpe_ratio": "夏普",
    "max_drawdown": "最大回撤",
    "win_rate": "胜率",
    "profit_loss_ratio": "盈亏比",
    "profit_factor": "盈利因子",
    "trade_count": "交易次数",
    "avg_holding_bars": "平均持仓K线",
    "total_fee": "总手续费",
    "total_slippage": "总滑点",
    "total_wear": "总额外成本",
    "total_cost": "总成本",
    "final_equity": "最终净值",
}

def zh_side(value: str) -> str:
    return {"long": "多", "short": "空"}.get(str(value), str(value))

def zh_exit(value: str) -> str:
    return {
        "signal_exit": "信号退出",
        "take_profit": "止盈",
        "stop_loss": "止损",
        "max_holding_bars": "最大持仓时间",
        "risk_stop": "风控退出",
        "end_of_backtest": "回测结束",
    }.get(str(value), str(value))


def metric_fmt(v, pct=False):
    if v is None or pd.isna(v):
        return "--"
    return f"{v:.2%}" if pct else f"{v:.3f}"


def section_header(kicker: str, title: str, desc: str) -> None:
    return




def render_chart(fig) -> None:
    fig.update_layout(dragmode="pan")
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "scrollZoom": True,
            "displayModeBar": True,
            "displaylogo": False,
            "modeBarButtonsToAdd": ["pan2d", "zoom2d", "resetScale2d"],
            "modeBarButtonsToRemove": ["lasso2d", "select2d"],
        },
    )


def plot_performance(eq: pd.DataFrame) -> None:
    if eq.empty:
        st.info("暂无净值数据。")
        return

    view = eq.copy()
    view["timestamp"] = pd.to_datetime(view["timestamp"], utc=True)
    view = view.sort_values("timestamp")
    view["equity"] = pd.to_numeric(view["equity"], errors="coerce")
    view = view.dropna(subset=["timestamp", "equity"])
    if view.empty:
        st.info("暂无可用净值数据。")
        return

    initial_equity = view["equity"].iloc[0]
    view["net_value"] = view["equity"] / initial_equity
    view["drawdown"] = view["equity"] / view["equity"].cummax() - 1

    # Only smooth the displayed line; keep the component as a plain visual chart.
    window = max(3, min(80, len(view) // 180))
    view["net_value_smooth"] = view["net_value"].rolling(window, min_periods=1).mean()
    view["drawdown_smooth"] = view["drawdown"].rolling(window, min_periods=1).mean()

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        row_heights=[0.62, 0.38],
    )
    fig.add_trace(
        go.Scatter(
            x=view["timestamp"],
            y=view["net_value_smooth"],
            name="净值",
            mode="lines",
            line=dict(color="#111827", width=2.2, shape="spline", smoothing=0.85),
            hoverinfo="skip",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=view["timestamp"],
            y=view["drawdown_smooth"],
            name="回撤",
            mode="lines",
            fill="tozeroy",
            line=dict(color="#E5484D", width=1.8, shape="spline", smoothing=0.85),
            fillcolor="rgba(229,72,77,.14)",
            hoverinfo="skip",
        ),
        row=2,
        col=1,
    )

    fig.update_yaxes(title_text="净值", row=1, col=1)
    fig.update_yaxes(title_text="回撤", tickformat=".0%", row=2, col=1)
    fig.update_layout(
        title="净值 / 回撤",
        height=500,
        showlegend=False,
        hovermode=False,
        dragmode=False,
        **PLOT_TEMPLATE["layout"],
    )
    fig.update_xaxes(rangeslider_visible=False, fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "staticPlot": True,
            "displayModeBar": False,
            "scrollZoom": False,
            "displaylogo": False,
        },
    )


@st.cache_data(show_spinner=False)
def load_csv(path: str, dates=None):
    return read_table(Path(path), parse_dates=dates)


def top_bar(symbol: str):
    return


def plot_kline(df: pd.DataFrame, title="K线", trades: pd.DataFrame | None = None):
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.75, 0.25])
    fig.add_trace(go.Candlestick(
        x=df["open_time"], open=df["open"], high=df["high"], low=df["low"], close=df["close"],
        increasing_line_color="#00C087", decreasing_line_color="#F6465D", name="K线"
    ), row=1, col=1)
    fig.add_trace(go.Bar(x=df["open_time"], y=df["volume"], marker_color="#263241", name="成交量"), row=2, col=1)
    if trades is not None and not trades.empty:
        trades = trades.copy()
        trades["entry_time"] = pd.to_datetime(trades["entry_time"], utc=True)
        trades["exit_time"] = pd.to_datetime(trades["exit_time"], utc=True)
        longs = trades[trades["side"] == "long"]
        shorts = trades[trades["side"] == "short"]
        fig.add_trace(go.Scatter(x=longs["entry_time"], y=longs["entry_price"], mode="markers", name="开多", marker=dict(color="#00C087", symbol="triangle-up", size=11)), row=1, col=1)
        fig.add_trace(go.Scatter(x=longs["exit_time"], y=longs["exit_price"], mode="markers", name="平多", marker=dict(color="#68D9B7", symbol="circle", size=8)), row=1, col=1)
        fig.add_trace(go.Scatter(x=shorts["entry_time"], y=shorts["entry_price"], mode="markers", name="开空", marker=dict(color="#F6465D", symbol="triangle-down", size=11)), row=1, col=1)
        fig.add_trace(go.Scatter(x=shorts["exit_time"], y=shorts["exit_price"], mode="markers", name="平空", marker=dict(color="#FF8997", symbol="circle", size=8)), row=1, col=1)
    fig.update_layout(title=title, xaxis_rangeslider_visible=False, height=640, **PLOT_TEMPLATE["layout"])
    render_chart(fig)


def filter_trades(trades: pd.DataFrame, mode: str) -> pd.DataFrame:
    if trades.empty:
        return trades
    out = trades.copy()
    if mode == "只看多单":
        out = out[out["side"] == "long"]
    elif mode == "只看空单":
        out = out[out["side"] == "short"]
    elif mode == "只看盈利":
        out = out[out["net_pnl"] > 0]
    elif mode == "只看亏损":
        out = out[out["net_pnl"] < 0]
    elif mode == "只看止盈":
        out = out[out["exit_reason"] == "take_profit"]
    elif mode == "只看止损":
        out = out[out["exit_reason"] == "stop_loss"]
    return out


def window_start_from_label(end_time: pd.Timestamp, label: str) -> pd.Timestamp | None:
    mapping = {
        "最近12小时": pd.Timedelta(hours=12),
        "最近1天": pd.Timedelta(days=1),
        "最近3天": pd.Timedelta(days=3),
        "最近7天": pd.Timedelta(days=7),
        "最近30天": pd.Timedelta(days=30),
    }
    if label == "全部":
        return None
    return end_time - mapping[label]


def _to_unix_seconds(series: pd.Series) -> list[int]:
    return (pd.to_datetime(series, utc=True).astype("int64") // 1_000_000_000).astype(int).tolist()


def render_tradingview_kline(
    kdf: pd.DataFrame,
    eq: pd.DataFrame,
    trades: pd.DataFrame,
    factor_name: str,
    long_threshold: float | None = None,
    short_threshold: float | None = None,
) -> None:
    """Render a TradingView Lightweight Charts review panel."""
    if kdf.empty:
        st.info("暂无K线数据。")
        return

    max_points = 20_000
    if len(kdf) > max_points:
        st.warning(f"当前区间K线过多，前端仅显示最后 {max_points:,} 根。请缩小显示范围获得更流畅体验。")
        min_time = kdf.tail(max_points)["open_time"].min()
        kdf = kdf[kdf["open_time"] >= min_time]
        if not trades.empty:
            trades = trades[pd.to_datetime(trades["entry_time"], utc=True) >= min_time]
        if not eq.empty:
            eq = eq[pd.to_datetime(eq["timestamp"], utc=True) >= min_time]

    times = _to_unix_seconds(kdf["open_time"])
    candles = [
        {
            "time": int(t),
            "open": float(o),
            "high": float(h),
            "low": float(l),
            "close": float(c),
        }
        for t, o, h, l, c in zip(times, kdf["open"], kdf["high"], kdf["low"], kdf["close"])
    ]
    volume = [
        {
            "time": int(t),
            "value": float(v),
            "color": "rgba(14,173,105,.35)" if c >= o else "rgba(229,72,77,.35)",
        }
        for t, o, c, v in zip(times, kdf["open"], kdf["close"], kdf["volume"])
    ]

    factor_data = []
    if factor_name in kdf.columns:
        for t, value in zip(times, kdf[factor_name]):
            if pd.notna(value):
                factor_data.append({"time": int(t), "value": float(value)})

    equity_data = []
    position_data = []
    if not eq.empty:
        eq = eq.copy()
        eq["timestamp"] = pd.to_datetime(eq["timestamp"], utc=True)
        for _, r in eq.iterrows():
            t = int(r["timestamp"].timestamp())
            if pd.notna(r.get("equity")):
                equity_data.append({"time": t, "value": float(r["equity"])})
            if pd.notna(r.get("position")):
                position_data.append({"time": t, "value": float(r["position"])})

    markers = []
    trade_rows = []

    def align_to_bar(ts: pd.Timestamp) -> int | None:
        unix_ts = int(pd.Timestamp(ts).timestamp())
        pos = pd.Series(times).searchsorted(unix_ts, side="right") - 1
        if pos < 0:
            return None
        return int(times[min(pos, len(times) - 1)])

    if trades is not None and not trades.empty:
        trades = trades.copy()
        trades["entry_time"] = pd.to_datetime(trades["entry_time"], utc=True)
        trades["exit_time"] = pd.to_datetime(trades["exit_time"], utc=True)
        for _, r in trades.iterrows():
            is_long = r["side"] == "long"
            entry_marker_time = align_to_bar(r["entry_time"])
            exit_marker_time = align_to_bar(r["exit_time"])
            if entry_marker_time is not None:
                markers.append({
                    "time": entry_marker_time,
                    "position": "belowBar" if is_long else "aboveBar",
                    "color": "#94A3B8",
                    "shape": "arrowUp" if is_long else "arrowDown",
                    "text": "多" if is_long else "空",
                })
            exit_is_stop = r["exit_reason"] == "stop_loss"
            if exit_marker_time is not None:
                markers.append({
                    "time": exit_marker_time,
                    "position": "aboveBar" if is_long else "belowBar",
                    "color": "#D97706" if exit_is_stop else "#64748B",
                    "shape": "circle",
                    "text": "止损" if exit_is_stop else ("平多" if is_long else "平空"),
                })
            trade_rows.append({
                "id": int(r["trade_id"]),
                "side": zh_side(r["side"]),
                "entry": str(r["entry_time"]),
                "exit": str(r["exit_time"]),
                "entryPrice": f"{float(r['entry_price']):,.2f}",
                "exitPrice": f"{float(r['exit_price']):,.2f}",
                "pnl": f"{float(r['net_pnl']):,.2f}",
                "ret": f"{float(r['return_pct']):.2%}",
                "reason": zh_exit(r["exit_reason"]),
            })

    payload = json.dumps(
        {
            "candles": candles,
            "volume": volume,
            "factor": factor_data,
            "equity": equity_data,
            "position": position_data,
            "markers": markers,
            "trades": trade_rows[:80],
            "factorName": factor_name,
            "longThreshold": long_threshold,
            "shortThreshold": short_threshold,
        },
        ensure_ascii=False,
    )

    html = f"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <script src="https://unpkg.com/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
  <style>
    html, body {{ margin:0; padding:0; background:#fff; font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif; color:#18202B; }}
    .wrap {{ border:1px solid #DCE3EA; border-radius:18px; overflow:hidden; background:#fff; box-shadow:0 12px 30px rgba(15,23,42,.06); }}
    .toolbar {{ display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; border-bottom:1px solid #E5EAF0; background:#FAFBFC; }}
    .title {{ font-weight:800; letter-spacing:-.02em; }}
    .hint {{ color:#64748B; font-size:12px; }}
    .legend {{ display:flex; gap:10px; flex-wrap:wrap; color:#64748B; font-size:12px; }}
    .dot {{ display:inline-block; width:6px; height:6px; border-radius:50%; margin-right:5px; opacity:.75; }}
    #chart {{ height:540px; }}
    #factor {{ height:150px; border-top:1px solid #EEF2F6; }}
    #equity {{ height:170px; border-top:1px solid #EEF2F6; }}
    #info {{ min-height:28px; padding:8px 14px; font-size:12px; color:#334155; border-top:1px solid #EEF2F6; background:#FBFCFE; }}
    .trade-panel {{ max-height:170px; overflow:auto; border-top:1px solid #EEF2F6; }}
    table {{ width:100%; border-collapse:collapse; font-size:12px; }}
    th {{ position:sticky; top:0; background:#F8FAFC; color:#64748B; text-align:left; padding:8px; border-bottom:1px solid #E5EAF0; }}
    td {{ padding:8px; border-bottom:1px solid #F1F5F9; white-space:nowrap; }}
    tr:hover {{ background:#FFF7ED; cursor:pointer; }}
    .pos {{ color:#0EAD69; font-weight:700; }} .neg {{ color:#E5484D; font-weight:700; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="toolbar">
      <div>
        <div class="title">TradingView K线复盘</div>
        <div class="hint">拖动平移 · 滚轮缩放 · 双击自动适配 · 点击交易表定位</div>
      </div>
      <div class="legend">
        <span><i class="dot" style="background:#94A3B8"></i>多/空信号</span>
        <span><i class="dot" style="background:#64748B"></i>平多/平空</span>
        <span><i class="dot" style="background:#D97706"></i>止损</span>
      </div>
    </div>
    <div id="chart"></div>
    <div id="factor"></div>
    <div id="equity"></div>
    <div id="info">移动鼠标查看K线详情。</div>
    <div class="trade-panel"><table id="trades"></table></div>
  </div>
<script>
const payload = {payload};
const chartOptions = {{
  layout: {{ background: {{ color: '#FFFFFF' }}, textColor: '#18202B', fontFamily: '-apple-system, BlinkMacSystemFont, PingFang SC, Microsoft YaHei, sans-serif' }},
  grid: {{ vertLines: {{ color: '#EEF2F6' }}, horzLines: {{ color: '#EEF2F6' }} }},
  crosshair: {{ mode: LightweightCharts.CrosshairMode.Normal }},
  rightPriceScale: {{ borderColor: '#CBD5E1' }},
  timeScale: {{ borderColor: '#CBD5E1', timeVisible: true, secondsVisible: false, rightOffset: 8, barSpacing: 6 }},
  localization: {{ priceFormatter: p => Number(p).toLocaleString(undefined, {{ maximumFractionDigits: 2 }}) }},
}};
function makeChart(id, h) {{
  const el = document.getElementById(id);
  const c = LightweightCharts.createChart(el, {{ ...chartOptions, width: el.clientWidth, height: h }});
  return c;
}}
const main = makeChart('chart', 540);
const candles = main.addCandlestickSeries({{
  upColor:'#0EAD69', downColor:'#E5484D', borderUpColor:'#0EAD69', borderDownColor:'#E5484D', wickUpColor:'#0EAD69', wickDownColor:'#E5484D'
}});
candles.setData(payload.candles);
if (candles.setMarkers) candles.setMarkers(payload.markers);
const vol = main.addHistogramSeries({{ priceFormat: {{ type:'volume' }}, priceScaleId:'', scaleMargins: {{ top:.82, bottom:0 }} }});
vol.setData(payload.volume);

const factorChart = makeChart('factor', 150);
const factorLine = factorChart.addLineSeries({{ color:'#2563EB', lineWidth:1, title:payload.factorName }});
factorLine.setData(payload.factor);
if (payload.longThreshold !== null) factorChart.addLineSeries({{ color:'#0EAD69', lineWidth:1, lineStyle:LightweightCharts.LineStyle.Dotted }}).setData(payload.factor.map(x => ({{time:x.time, value:payload.longThreshold}})));
if (payload.shortThreshold !== null) factorChart.addLineSeries({{ color:'#E5484D', lineWidth:1, lineStyle:LightweightCharts.LineStyle.Dotted }}).setData(payload.factor.map(x => ({{time:x.time, value:payload.shortThreshold}})));

const equityChart = makeChart('equity', 170);
const equity = equityChart.addLineSeries({{ color:'#111827', lineWidth:1.5, title:'净值' }});
equity.setData(payload.equity);
const pos = equityChart.addHistogramSeries({{ color:'rgba(247,147,26,.38)', priceScaleId:'left', title:'仓位' }});
pos.setData(payload.position);

const charts = [main, factorChart, equityChart];
charts.forEach(source => {{
  source.timeScale().subscribeVisibleLogicalRangeChange(range => {{
    charts.forEach(target => {{ if (target !== source) target.timeScale().setVisibleLogicalRange(range); }});
  }});
  source.timeScale().fitContent();
}});
window.addEventListener('resize', () => {{
  main.applyOptions({{ width: document.getElementById('chart').clientWidth }});
  factorChart.applyOptions({{ width: document.getElementById('factor').clientWidth }});
  equityChart.applyOptions({{ width: document.getElementById('equity').clientWidth }});
}});

const info = document.getElementById('info');
main.subscribeCrosshairMove(param => {{
  if (!param || !param.time || !param.seriesData) return;
  const bar = param.seriesData.get(candles);
  if (!bar) return;
  const pct = ((bar.close / bar.open - 1) * 100).toFixed(3);
  info.innerHTML = `时间：${{new Date(param.time * 1000).toISOString().replace('T',' ').slice(0,16)}}　开：${{bar.open.toFixed(2)}}　高：${{bar.high.toFixed(2)}}　低：${{bar.low.toFixed(2)}}　收：${{bar.close.toFixed(2)}}　涨跌：${{pct}}%`;
}});

const table = document.getElementById('trades');
if (payload.trades.length) {{
  table.innerHTML = '<thead><tr><th>ID</th><th>方向</th><th>开仓</th><th>平仓</th><th>开仓价</th><th>平仓价</th><th>净收益</th><th>收益率</th><th>退出</th></tr></thead><tbody>' +
    payload.trades.map(t => `<tr data-time="${{Date.parse(t.entry)/1000}}"><td>${{t.id}}</td><td>${{t.side}}</td><td>${{t.entry.slice(0,16)}}</td><td>${{t.exit.slice(0,16)}}</td><td>${{t.entryPrice}}</td><td>${{t.exitPrice}}</td><td class="${{parseFloat(t.pnl.replace(/,/g,''))>=0?'pos':'neg'}}">${{t.pnl}}</td><td>${{t.ret}}</td><td>${{t.reason}}</td></tr>`).join('') + '</tbody>';
  table.querySelectorAll('tr[data-time]').forEach(row => {{
    row.addEventListener('click', () => {{
      const t = Number(row.dataset.time);
      main.timeScale().setVisibleRange({{ from: t - 6*3600, to: t + 6*3600 }});
    }});
  }});
}} else {{
  table.innerHTML = '<tbody><tr><td style="color:#64748B;">当前筛选区间没有交易。</td></tr></tbody>';
}}
</script>
</body>
</html>
"""
    components.html(html, height=920, scrolling=False)


def plot_trade_review(
    kdf: pd.DataFrame,
    eq: pd.DataFrame,
    trades: pd.DataFrame,
    factor_name: str,
    long_threshold: float | None = None,
    short_threshold: float | None = None,
) -> None:
    render_tradingview_kline(kdf, eq, trades, factor_name, long_threshold, short_threshold)


def render_tradingview_data_kline(kdf: pd.DataFrame, title: str = "K线浏览") -> None:
    """Render a clean TradingView Lightweight Charts Kline for the Data module."""
    if kdf.empty:
        st.info("暂无K线数据。")
        return
    max_points = 30_000
    if len(kdf) > max_points:
        st.warning(f"当前区间K线过多，前端仅显示最后 {max_points:,} 根。")
        kdf = kdf.tail(max_points)

    kdf = kdf.copy()
    kdf["open_time"] = pd.to_datetime(kdf["open_time"], utc=True)
    times = _to_unix_seconds(kdf["open_time"])
    candles = [
        {"time": int(t), "open": float(o), "high": float(h), "low": float(l), "close": float(c)}
        for t, o, h, l, c in zip(times, kdf["open"], kdf["high"], kdf["low"], kdf["close"])
    ]
    volume = [
        {
            "time": int(t),
            "value": float(v),
            "color": "rgba(14,173,105,.35)" if c >= o else "rgba(229,72,77,.35)",
        }
        for t, o, c, v in zip(times, kdf["open"], kdf["close"], kdf["volume"])
    ]
    payload = json.dumps({"title": title, "candles": candles, "volume": volume}, ensure_ascii=False)
    html = f"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <script src="https://unpkg.com/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
  <style>
    html, body {{ margin:0; padding:0; background:#fff; font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif; color:#18202B; }}
    .wrap {{ border:1px solid #DCE3EA; border-radius:18px; overflow:hidden; background:#fff; box-shadow:0 12px 30px rgba(15,23,42,.06); }}
    .toolbar {{ display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 14px; border-bottom:1px solid #E5EAF0; background:#FAFBFC; }}
    .title {{ font-weight:800; letter-spacing:-.02em; }}
    .hint {{ color:#64748B; font-size:12px; margin-top:3px; }}
    #chart {{ height:620px; }}
    #info {{ min-height:28px; padding:8px 14px; font-size:12px; color:#334155; border-top:1px solid #EEF2F6; background:#FBFCFE; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="toolbar">
      <div>
        <div class="title">{title}</div>
        <div class="hint">TradingView Lightweight Charts · 拖动平移 · 滚轮缩放 · 双击自动适配</div>
      </div>
      <div class="hint">K线 + 成交量</div>
    </div>
    <div id="chart"></div>
    <div id="info">移动鼠标查看K线详情。</div>
  </div>
<script>
const payload = {payload};
const el = document.getElementById('chart');
const chart = LightweightCharts.createChart(el, {{
  width: el.clientWidth,
  height: 620,
  layout: {{ background: {{ color: '#FFFFFF' }}, textColor: '#18202B', fontFamily: '-apple-system, BlinkMacSystemFont, PingFang SC, Microsoft YaHei, sans-serif' }},
  grid: {{ vertLines: {{ color: '#EEF2F6' }}, horzLines: {{ color: '#EEF2F6' }} }},
  crosshair: {{ mode: LightweightCharts.CrosshairMode.Normal }},
  rightPriceScale: {{ borderColor: '#CBD5E1' }},
  timeScale: {{ borderColor: '#CBD5E1', timeVisible: true, secondsVisible: false, rightOffset: 8, barSpacing: 6 }},
  localization: {{ priceFormatter: p => Number(p).toLocaleString(undefined, {{ maximumFractionDigits: 2 }}) }},
}});
const candles = chart.addCandlestickSeries({{
  upColor:'#0EAD69', downColor:'#E5484D', borderUpColor:'#0EAD69', borderDownColor:'#E5484D', wickUpColor:'#0EAD69', wickDownColor:'#E5484D'
}});
candles.setData(payload.candles);
const vol = chart.addHistogramSeries({{ priceFormat: {{ type:'volume' }}, priceScaleId:'', scaleMargins: {{ top:.82, bottom:0 }} }});
vol.setData(payload.volume);
chart.timeScale().fitContent();
window.addEventListener('resize', () => chart.applyOptions({{ width: el.clientWidth }}));
const info = document.getElementById('info');
chart.subscribeCrosshairMove(param => {{
  if (!param || !param.time || !param.seriesData) return;
  const bar = param.seriesData.get(candles);
  if (!bar) return;
  const pct = ((bar.close / bar.open - 1) * 100).toFixed(3);
  info.innerHTML = `时间：${{new Date(param.time * 1000).toISOString().replace('T',' ').slice(0,16)}}　开：${{bar.open.toFixed(2)}}　高：${{bar.high.toFixed(2)}}　低：${{bar.low.toFixed(2)}}　收：${{bar.close.toFixed(2)}}　涨跌：${{pct}}%`;
}});
</script>
</body>
</html>
"""
    components.html(html, height=735, scrolling=False)


def data_page(symbol: str):
    section_header("数据模块", "数据", "检查K线覆盖、缺失、重复和异常值，并快速浏览行情走势。")
    intervals = ["1m", "3m", "15m", "1h", "4h", "1d", "3d", "7d"]
    rows = []
    for interval in intervals:
        q = load_csv(str(quality_path(symbol, interval)))
        if not q.empty:
            rows.append(q.iloc[0].to_dict())
    if rows:
        qdf = pd.DataFrame(rows)
        c = st.columns(4)
        c[0].metric("周期数", len(qdf))
        c[1].metric("缺失K线", int(qdf["missing_rows"].sum()))
        c[2].metric("重复K线", int(qdf["duplicate_rows"].sum()))
        c[3].metric("异常行", int(qdf["invalid_rows"].sum()))
        st.dataframe(qdf.rename(columns=QUALITY_COLUMNS), use_container_width=True, hide_index=True)
    else:
        st.info("暂无数据质量报告，请先运行 validate_data.py。")
    st.markdown("**K线周期**")
    interval = st.radio("K线周期", intervals, horizontal=True, key="data_interval", label_visibility="collapsed")
    df = load_csv(str(clean_klines_path(symbol, interval)), ["open_time", "close_time"])
    if not df.empty:
        render_tradingview_data_kline(df, f"{symbol} {interval} K线浏览")


def factor_page(symbol: str):
    section_header("因子模块", "因子", "管理因子定义、参数实例和评估结果。")
    factor_cfg = load_yaml("config/factor.yaml")
    intervals = ["1m", "3m", "15m", "1h", "4h", "1d", "3d", "7d"]
    tabs = st.tabs(["因子库", "因子详情", "因子评估"])

    with tabs[0]:
        library = pd.DataFrame(factor_library_rows(factor_cfg))
        if library.empty:
            st.info("暂无因子注册信息。")
        else:
            c = st.columns(4)
            c[0].metric("因子模板", len(library))
            c[1].metric("启用模板", int(library["启用"].sum()))
            c[2].metric("因子实例", len(expand_factor_instances(factor_cfg, enabled_only=False)))
            c[3].metric("启用实例", len(enabled_factor_columns(factor_cfg)))
            st.dataframe(library, use_container_width=True, hide_index=True)
            st.caption("因子启用、参数和公式目前通过 config/factor.yaml 管理。")

    with tabs[1]:
        groups = factor_cfg.get("factor_groups", [])
        if not groups:
            st.info("暂无因子。")
        else:
            names = [f"{g.get('name', g.get('id'))} ({g.get('id')})" for g in groups]
            selected_name = st.selectbox("选择因子", names)
            group = groups[names.index(selected_name)]
            detail_cols = st.columns(3)
            detail_cols[0].metric("状态", str(group.get("status", "active")))
            detail_cols[1].metric("启用", "是" if group.get("enabled", True) else "否")
            detail_cols[2].metric("方向", str(group.get("direction", "unknown")))
            st.markdown("**公式**")
            st.code(group.get("formula", ""), language="text")
            st.markdown("**说明**")
            st.write(group.get("description", ""))
            info = pd.DataFrame([
                {"项目": "因子ID", "内容": group.get("id")},
                {"项目": "分类", "内容": group.get("category", "未分类")},
                {"项目": "输入字段", "内容": ", ".join(group.get("inputs", []))},
                {"项目": "参数", "内容": json.dumps(group.get("params", {}), ensure_ascii=False)},
                {"项目": "适用周期", "内容": ", ".join(group.get("intervals", []))},
                {"项目": "标签", "内容": ", ".join(group.get("tags", []))},
            ])
            st.dataframe(info, use_container_width=True, hide_index=True)
            instances = [i.__dict__ for i in expand_factor_instances({"factor_groups": [group]}, enabled_only=False)]
            st.markdown("**因子实例**")
            st.dataframe(pd.DataFrame(instances), use_container_width=True, hide_index=True)

    with tabs[2]:
        interval = st.selectbox("周期", intervals, key="factor_interval")
        summary = load_csv(str(factor_summary_path(symbol, interval)))
        if summary.empty:
            st.info("暂无因子评估结果，请先运行 build_factors.py 和 evaluate_factors.py。")
            return
        enabled = enabled_factor_columns(factor_cfg)
        summary = summary[summary["factor"].isin(enabled)]
        if summary.empty:
            st.info("当前启用因子暂无评估结果。")
            return
        c = st.columns(4)
        best = summary.sort_values("icir", ascending=False, na_position="last").iloc[0]
        c[0].metric("启用因子", len(enabled))
        c[1].metric("最佳实例", str(best["factor"]))
        c[2].metric("Spearman IC", metric_fmt(best["spearman_ic"]))
        c[3].metric("ICIR", metric_fmt(best["icir"]))
        st.dataframe(summary.rename(columns=FACTOR_COLUMNS), use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("**推荐阈值**")
        thresholds = load_csv(str(factor_threshold_path(symbol, interval)))
        if thresholds.empty:
            st.info("暂无推荐阈值，请重新运行 evaluate_factors.py。")
        else:
            eval_factors = sorted(thresholds["factor"].dropna().unique().tolist())
            selected_factor = st.selectbox("因子实例", eval_factors, key="threshold_factor")
            factor_thresholds = thresholds[thresholds["factor"] == selected_factor]
            horizons = sorted(factor_thresholds["horizon"].dropna().unique().tolist())
            selected_horizon = st.selectbox("预测周期", horizons, key="threshold_horizon")
            view = factor_thresholds[factor_thresholds["horizon"] == selected_horizon]
            rec = view[view["recommended"] == True]
            long_rec = rec[rec["side"] == "long"]
            short_rec = rec[rec["side"] == "short"]
            tc = st.columns(3)
            tc[0].metric("推荐做多阈值", f"{long_rec.iloc[0]['threshold']:.4f}" if not long_rec.empty else "--")
            tc[1].metric("推荐做空阈值", f"{short_rec.iloc[0]['threshold']:.4f}" if not short_rec.empty else "--")
            tc[2].metric("预测周期", f"{int(selected_horizon)} bars")
            display = view.copy()
            display["方向"] = display["side"].map({"long": "做多", "short": "做空"})
            display = display.rename(columns={
                "quantile": "分位数",
                "threshold": "阈值",
                "sample_count": "样本数",
                "mean_return": "平均未来收益",
                "median_return": "未来收益中位数",
                "win_rate": "胜率",
                "score": "评分",
                "recommended": "推荐",
            })
            cols = ["方向", "分位数", "阈值", "样本数", "平均未来收益", "未来收益中位数", "胜率", "评分", "推荐"]
            st.dataframe(display[cols], use_container_width=True, hide_index=True)


def strategy_page(symbol: str):
    section_header("策略模块", "策略", "先在上方调整回测参数，下方查看指标、净值回撤和K线买卖点。")
    cfg = load_yaml("config/strategy.yaml")
    factor_cfg = load_yaml("config/factor.yaml")
    all_intervals = ["1m", "3m", "15m", "1h", "4h", "1d", "3d", "7d"]

    st.markdown("<div class='strategy-panel-title'>策略配置</div>", unsafe_allow_html=True)

    object_box = st.container(border=True)
    with object_box:
        st.markdown("**策略对象**")
        obj_cols = st.columns([1, 1.35, 1, 1, 1])
        interval = obj_cols[0].selectbox("交易周期", all_intervals)
        all_instances = expand_factor_instances(factor_cfg, enabled_only=True)
        interval_instances = [item for item in all_instances if not item.intervals or interval in item.intervals]
        factor_options = [item.instance_id for item in interval_instances]
        if not factor_options:
            st.warning("当前周期没有启用因子，请先在 config/factor.yaml 中启用对应周期。")
            return
        default_factor = cfg["strategy"].get("factor", factor_options[0])
        default_index = factor_options.index(default_factor) if default_factor in factor_options else 0
        factor = obj_cols[1].selectbox("交易因子", factor_options, index=default_index)
        selected_factor = next(item for item in interval_instances if item.instance_id == factor)
        signal_mode_label = obj_cols[2].selectbox("信号模式", ["趋势跟随", "均值回归"])
        signal_mode = "trend_following" if signal_mode_label == "趋势跟随" else "mean_reversion"
        start_date = obj_cols[3].text_input("开始日期", value=str(cfg.get("backtest", {}).get("start_date") or ""), placeholder="YYYY-MM-DD")
        end_date = obj_cols[4].text_input("结束日期", value=str(cfg.get("backtest", {}).get("end_date") or ""), placeholder="YYYY-MM-DD")
        st.caption(f"{selected_factor.group_name} · {selected_factor.formula} · 参数 {json.dumps(selected_factor.params, ensure_ascii=False)}")

    thresholds = load_csv(str(factor_threshold_path(symbol, interval)))

    rec_box = st.container(border=True)
    with rec_box:
        st.markdown("**推荐阈值**")
        rec_cols = st.columns([1, 1, 1, 1, 1.2])
        horizons = load_yaml("config/factor.yaml").get("horizons", [3, 5, 10, 20, 60])
        horizon = rec_cols[0].selectbox("预测周期", horizons, index=2)
        use_recommended = rec_cols[1].checkbox("使用推荐", value=True)
        rec_long = rec_short = None
        long_score = short_score = None
        long_win = short_win = None
        if not thresholds.empty:
            rec = thresholds[(thresholds["factor"] == factor) & (thresholds["horizon"] == horizon) & (thresholds["recommended"] == True)]
            long_rows = rec[rec["side"] == "long"]
            short_rows = rec[rec["side"] == "short"]
            if not long_rows.empty:
                rec_long = float(long_rows.iloc[0]["threshold"])
                long_score = float(long_rows.iloc[0].get("score", 0))
                long_win = float(long_rows.iloc[0].get("win_rate", 0))
            if not short_rows.empty:
                rec_short = float(short_rows.iloc[0]["threshold"])
                short_score = float(short_rows.iloc[0].get("score", 0))
                short_win = float(short_rows.iloc[0].get("win_rate", 0))
        rec_cols[2].metric("做多建议", f"{rec_long:.4f}" if rec_long is not None else "--")
        rec_cols[3].metric("做空建议", f"{rec_short:.4f}" if rec_short is not None else "--")
        if long_win is not None or short_win is not None:
            rec_cols[4].caption(f"多胜率 {metric_fmt(long_win, True)} / 空胜率 {metric_fmt(short_win, True)}")
        else:
            rec_cols[4].caption("暂无推荐结果，请先评估因子。")

    default_long = rec_long if use_recommended and rec_long is not None else float(cfg["signal"]["long_threshold"])
    default_short = rec_short if use_recommended and rec_short is not None else float(cfg["signal"]["short_threshold"])

    core_left, core_right = st.columns(2)
    with core_left:
        entry_box = st.container(border=True)
        with entry_box:
            st.markdown("**入场规则**")
            entry_cols = st.columns(2)
            long_th = entry_cols[0].number_input("做多阈值", value=float(default_long), format="%.6f")
            short_th = entry_cols[1].number_input("做空阈值", value=float(default_short), format="%.6f")
            side_cols = st.columns(3)
            allow_long = side_cols[0].checkbox("允许做多", value=bool(cfg["signal"].get("allow_long", True)))
            allow_short = side_cols[1].checkbox("允许做空", value=bool(cfg["portfolio"].get("allow_short", True)))
            confirmation_bars = side_cols[2].number_input("连续确认", min_value=1, max_value=50, value=int(cfg["signal"].get("confirmation_bars", 1)), step=1)

    with core_right:
        exit_box = st.container(border=True)
        with exit_box:
            st.markdown("**出场规则**")
            exit_cols = st.columns(2)
            long_exit_threshold = exit_cols[0].number_input("做多退出阈值", value=float(cfg["signal"].get("long_exit_threshold", cfg["signal"].get("exit_threshold", 0.0))), format="%.6f")
            short_exit_threshold = exit_cols[1].number_input("做空退出阈值", value=float(cfg["signal"].get("short_exit_threshold", cfg["signal"].get("exit_threshold", 0.0))), format="%.6f")
            risk_cols = st.columns(3)
            take_profit_pct = risk_cols[0].number_input("止盈(%)", value=float(cfg["risk"]["take_profit"]) * 100, format="%.3f")
            stop_loss_pct = risk_cols[1].number_input("止损(%)", value=float(cfg["risk"]["stop_loss"]) * 100, format="%.3f")
            max_holding_bars = risk_cols[2].number_input("最大持仓K线", min_value=1, max_value=10000, value=int(cfg["risk"].get("max_holding_bars", 60)), step=1)

    portfolio_box = st.container(border=True)
    with portfolio_box:
        st.markdown("**仓位与成本**")
        port_cols = st.columns([1, 1, 1, 1])
        position_size_pct = port_cols[0].number_input("单次仓位(%)", min_value=1.0, max_value=100.0, value=float(cfg["portfolio"].get("position_size", 1.0)) * 100, format="%.1f")
        leverage = port_cols[1].slider("杠杆倍率", 1.0, 5.0, float(cfg["portfolio"]["leverage"]), 0.5)
        initial_cash = port_cols[2].number_input("初始资金", min_value=100.0, value=float(cfg["portfolio"].get("initial_cash", 10000)), step=100.0)
        cooldown_bars = port_cols[3].number_input("平仓后冷却", min_value=0, max_value=500, value=int(cfg["signal"].get("cooldown_bars", 0)), step=1)
        with st.expander("高级成本设置", expanded=False):
            cost_cols = st.columns(3)
            fee_pct = cost_cols[0].number_input("手续费(%)", value=float(cfg["cost"]["fee_rate"]) * 100, format="%.4f")
            slippage_pct = cost_cols[1].number_input("滑点(%)", value=float(cfg["cost"]["slippage_rate"]) * 100, format="%.4f")
            wear_pct = cost_cols[2].number_input("额外磨损(%)", value=float(cfg["cost"]["wear_rate"]) * 100, format="%.4f")
        st.caption("执行方式：t 时刻产生信号，t+1 K线开盘价成交；当前策略暂不计资金费率。")

    run_cols = st.columns([1, 4])
    run = run_cols[0].button("运行回测", use_container_width=True)

    fee = fee_pct / 100
    slippage = slippage_pct / 100
    wear = wear_pct / 100
    stop_loss = stop_loss_pct / 100
    take_profit = take_profit_pct / 100
    position_size = position_size_pct / 100
    start_date = start_date.strip() or None
    end_date = end_date.strip() or None

    if run:
        bt_cfg = BacktestConfig(
            symbol=symbol,
            interval=interval,
            factor=factor,
            long_threshold=long_th,
            short_threshold=short_th,
            long_exit_threshold=long_exit_threshold,
            short_exit_threshold=short_exit_threshold,
            initial_cash=initial_cash,
            leverage=leverage,
            max_leverage=float(cfg["portfolio"]["max_leverage"]),
            position_size=position_size,
            allow_long=allow_long,
            allow_short=allow_short,
            signal_mode=signal_mode,
            confirmation_bars=int(confirmation_bars),
            cooldown_bars=int(cooldown_bars),
            fee_rate=fee,
            slippage_rate=slippage,
            wear_rate=wear,
            stop_loss=stop_loss,
            take_profit=take_profit,
            max_holding_bars=int(max_holding_bars),
            signal_lag_bars=int(cfg["execution"]["signal_lag_bars"]),
            start_date=start_date,
            end_date=end_date,
        )
        with st.spinner("正在回测..."):
            run_dir = run_threshold_backtest(bt_cfg)
        st.success(f"已保存回测： {run_dir.name}")

    st.markdown("---")
    st.subheader("回测结果")
    runs_root = ROOT / "data" / "results" / "strategy" / "runs"
    runs = sorted([p for p in runs_root.glob("*") if p.is_dir()], reverse=True)
    if not runs:
        st.info("暂无策略回测记录。")
        return

    run_names = [p.name for p in runs]
    selected = st.selectbox("回测记录", run_names)
    run_dir = runs_root / selected
    metrics = json.loads((run_dir / "metrics.json").read_text())
    run_cfg = load_yaml(run_dir / "config.yaml")
    run_interval = run_cfg.get("interval", interval)
    run_factor = run_cfg.get("factor", factor)
    run_long_threshold = run_cfg.get("long_threshold", long_th)
    run_short_threshold = run_cfg.get("short_threshold", short_th)

    c = st.columns(6)
    c[0].metric("夏普", metric_fmt(metrics.get("sharpe_ratio")))
    c[1].metric("胜率", metric_fmt(metrics.get("win_rate"), True))
    c[2].metric("盈亏比", metric_fmt(metrics.get("profit_loss_ratio")))
    c[3].metric("最大回撤", metric_fmt(metrics.get("max_drawdown"), True))
    c[4].metric("月化收益", metric_fmt(metrics.get("monthly_return"), True))
    c[5].metric("年化收益", metric_fmt(metrics.get("annual_return"), True))

    eq = load_csv(str(run_dir / "equity_curve.csv"), ["timestamp"])
    trades = load_csv(str(run_dir / "trades.csv"), ["entry_time", "exit_time", "signal_time"])
    plot_performance(eq)

    st.markdown("---")
    st.subheader("K线买卖点复盘")
    tool_cols = st.columns([1, 1, 1, 1, 1])
    review_interval = tool_cols[0].selectbox("K线周期", ["1m", "3m", "15m", "1h", "4h", "1d", "3d", "7d"], index=["1m", "3m", "15m", "1h", "4h", "1d", "3d", "7d"].index(run_interval) if run_interval in ["1m", "3m", "15m", "1h", "4h", "1d", "3d", "7d"] else 0)
    review_range = tool_cols[1].selectbox(
        "显示范围",
        ["最近12小时", "最近1天", "最近3天", "最近7天", "最近30天", "全部"],
        index=2,
    )
    trade_filter = tool_cols[2].selectbox(
        "交易过滤",
        ["全部交易", "只看多单", "只看空单", "只看盈利", "只看亏损", "只看止盈", "只看止损"],
    )
    recent_n = tool_cols[3].slider("最近N笔交易", 10, 300, 80, 10)
    focus_trade = tool_cols[4].selectbox("定位交易", ["不定位"] + trades["trade_id"].tail(200).astype(str).tolist() if not trades.empty else ["不定位"])

    kdf = load_csv(str(features_path(symbol, review_interval)), ["open_time", "close_time"])
    if not kdf.empty:
        kdf["open_time"] = pd.to_datetime(kdf["open_time"], utc=True)
        trades_view = filter_trades(trades, trade_filter).tail(recent_n)
        if not trades_view.empty:
            trades_view["entry_time"] = pd.to_datetime(trades_view["entry_time"], utc=True)
            trades_view["exit_time"] = pd.to_datetime(trades_view["exit_time"], utc=True)

        if focus_trade != "不定位" and not trades.empty:
            selected_trade = trades[trades["trade_id"].astype(str) == focus_trade].iloc[0]
            center = pd.Timestamp(selected_trade["entry_time"])
            start = center - pd.Timedelta(hours=8)
            end = center + pd.Timedelta(hours=8)
        else:
            end = kdf["open_time"].max()
            start = window_start_from_label(end, review_range)
            if start is None:
                start = kdf["open_time"].min()

        kdf_view = kdf[(kdf["open_time"] >= start) & (kdf["open_time"] <= end)]
        trades_view = trades_view[(trades_view["entry_time"] >= start) & (trades_view["entry_time"] <= end)] if not trades_view.empty else trades_view
        eq_view = eq.copy()
        eq_view["timestamp"] = pd.to_datetime(eq_view["timestamp"], utc=True)
        eq_view = eq_view[(eq_view["timestamp"] >= start) & (eq_view["timestamp"] <= end)]

        stat_cols = st.columns(5)
        if not kdf_view.empty:
            range_ret = kdf_view["close"].iloc[-1] / kdf_view["open"].iloc[0] - 1
            stat_cols[0].metric("区间涨跌", metric_fmt(range_ret, True))
            stat_cols[1].metric("区间最高", f"{kdf_view['high'].max():,.2f}")
            stat_cols[2].metric("区间最低", f"{kdf_view['low'].min():,.2f}")
        stat_cols[3].metric("区间交易数", len(trades_view))
        stat_cols[4].metric("区间净收益", f"{trades_view['net_pnl'].sum():,.2f}" if not trades_view.empty else "0.00")

        plot_trade_review(
            kdf_view,
            eq_view,
            trades_view,
            run_factor,
            long_threshold=run_long_threshold,
            short_threshold=run_short_threshold,
        )

    st.subheader("交易明细")
    trades_display = trades.tail(200).copy()
    if not trades_display.empty:
        trades_display["side"] = trades_display["side"].map(zh_side)
        trades_display["exit_reason"] = trades_display["exit_reason"].map(zh_exit)
    st.dataframe(trades_display.rename(columns=TRADE_COLUMNS), use_container_width=True, hide_index=True)


def runs_page(symbol: str):
    section_header("实验记录", "实验记录", "沉淀每次回测参数和结果，便于对比不同策略假设。")
    runs_root = ROOT / "data" / "results" / "strategy" / "runs"
    rows = []
    for p in sorted(runs_root.glob("*"), reverse=True):
        if not (p / "metrics.json").exists():
            continue
        m = json.loads((p / "metrics.json").read_text())
        rows.append({"run_id": p.name, **m})
    if rows:
        st.dataframe(pd.DataFrame(rows).rename(columns=RUN_COLUMNS), use_container_width=True, hide_index=True)
    else:
        st.info("暂无实验记录。")


def main():
    cfg = load_yaml("config/data.yaml")
    symbol = cfg["symbol"]
    st.markdown(
        '<div class="global-nav"><div class="global-nav-brand">BTCUSDT · Binance Futures · 本地研究模式</div></div>',
        unsafe_allow_html=True,
    )
    options = ["数据", "因子", "策略", "实验记录"]
    if hasattr(st, "segmented_control"):
        page = st.segmented_control("模块切换", options, default=options[0], label_visibility="collapsed")
    else:
        page = st.radio("模块切换", options, horizontal=True, label_visibility="collapsed")
    if page == "数据":
        data_page(symbol)
    elif page == "因子":
        factor_page(symbol)
    elif page == "策略":
        strategy_page(symbol)
    else:
        runs_page(symbol)


if __name__ == "__main__":
    main()

import argparse
import os
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

LOG_LINE_RE = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) - "
    r"(?P<logger>[^ ]+) - (?P<level>[^ ]+) - (?P<message>.*)$"
)
TRADE_SIGNAL_RE = re.compile(
    r"Prob=(?P<prob>[\d.]+), Final signal=(?P<signal>-?\d+) for (?P<symbol>[A-Za-z0-9_]+)"
)
TRADE_TRAIL_RE = re.compile(
    r"(?P<symbol>[A-Za-z0-9_]+) (?P<side>BUY|SELL) TRAIL \| "
    r"Price=(?P<price>[\d.]+) ATR=(?P<atr>[\d.]+) SL=(?P<sl>[\d.]+) TP=(?P<tp>[\d.]+)"
)
PROFIT_CHECK_RE = re.compile(
    r"Profit check: current=(?P<current>[\d.]+), baseline=(?P<baseline>[\d.]+), profit=(?P<profit>-?[\d.]+)%"
)


def parse_log_line(line):
    match = LOG_LINE_RE.match(line)
    if not match:
        return None

    parsed = match.groupdict()
    try:
        parsed["timestamp"] = datetime.strptime(parsed["timestamp"], "%Y-%m-%d %H:%M:%S,%f")
    except ValueError:
        return None

    return parsed


def read_logs(log_dir):
    log_dir = Path(log_dir)
    if not log_dir.exists() or not log_dir.is_dir():
        raise FileNotFoundError(f"Log directory not found: {log_dir}")

    rows = []
    for path in sorted(log_dir.glob("*.log*")):
        if path.is_dir():
            continue
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                text = line.strip()
                if not text:
                    continue
                parsed = parse_log_line(text)
                if parsed is None:
                    continue
                parsed["source_file"] = path.name
                rows.append(parsed)

    if not rows:
        return pd.DataFrame(columns=["timestamp", "logger", "level", "message", "source_file"])

    df = pd.DataFrame(rows)
    df["date"] = df["timestamp"].dt.date
    df["hour"] = df["timestamp"].dt.hour
    return df


def extract_trade_signals(df):
    records = []
    for _, row in df[df["logger"] == "trades"].iterrows():
        match = TRADE_SIGNAL_RE.search(row["message"])
        if not match:
            continue
        data = match.groupdict()
        data["timestamp"] = row["timestamp"]
        data["source_file"] = row["source_file"]
        data["prob"] = float(data["prob"])
        data["signal"] = int(data["signal"])
        records.append(data)

    if not records:
        return pd.DataFrame(
            columns=["timestamp", "source_file", "symbol", "signal", "prob"]
        )

    trade_df = pd.DataFrame(records)
    trade_df["signal_name"] = trade_df["signal"].map({-1: "sell", 0: "neutral", 1: "buy"})
    return trade_df


def extract_profit_checks(df):
    records = []
    for _, row in df[df["logger"] == "system"].iterrows():
        match = PROFIT_CHECK_RE.search(row["message"])
        if not match:
            continue
        data = match.groupdict()
        data["timestamp"] = row["timestamp"]
        data["source_file"] = row["source_file"]
        data["current"] = float(data["current"])
        data["baseline"] = float(data["baseline"])
        data["profit"] = float(data["profit"])
        records.append(data)

    if not records:
        return pd.DataFrame(
            columns=["timestamp", "source_file", "current", "baseline", "profit"]
        )

    profit_df = pd.DataFrame(records)
    profit_df = profit_df.sort_values("timestamp").reset_index(drop=True)
    return profit_df


def extract_trade_trail(df):
    records = []
    for _, row in df[df["logger"] == "trades"].iterrows():
        match = TRADE_TRAIL_RE.search(row["message"])
        if not match:
            continue
        data = match.groupdict()
        data["timestamp"] = row["timestamp"]
        data["source_file"] = row["source_file"]
        data["price"] = float(data["price"])
        data["atr"] = float(data["atr"])
        data["sl"] = float(data["sl"])
        data["tp"] = float(data["tp"])
        records.append(data)

    if not records:
        return pd.DataFrame(
            columns=["timestamp", "source_file", "symbol", "side", "price", "atr", "sl", "tp"]
        )

    return pd.DataFrame(records)


def build_summary(df, trade_df, profit_df):
    summary = []
    summary.append(f"Log entries loaded: {len(df)}")
    summary.append(f"Log files scanned: {df['source_file'].nunique()}")
    summary.append("")

    summary.append("Entries by logger:")
    logger_counts = df["logger"].value_counts()
    for logger, count in logger_counts.items():
        summary.append(f"  {logger}: {count}")

    summary.append("")
    summary.append("Entries by level:")
    level_counts = df["level"].value_counts()
    for level, count in level_counts.items():
        summary.append(f"  {level}: {count}")

    summary.append("")
    summary.append("Daily entry counts:")
    daily_counts = df.groupby("date").size().sort_index()
    for date, count in daily_counts.items():
        summary.append(f"  {date}: {count}")

    if not trade_df.empty:
        summary.append("")
        summary.append("Trade signal summary:")
        signal_counts = trade_df["signal_name"].value_counts()
        for signal, count in signal_counts.items():
            summary.append(f"  {signal}: {count}")
        symbol_counts = trade_df["symbol"].value_counts().head(10)
        summary.append("  Top symbols:")
        for symbol, count in symbol_counts.items():
            summary.append(f"    {symbol}: {count}")
        summary.append(
            f"  Average probability: {trade_df['prob'].mean():.2f}"
        )

    if not profit_df.empty:
        summary.append("")
        summary.append("Profit check summary:")
        summary.append(f"  Records: {len(profit_df)}")
        summary.append(f"  Profit min: {profit_df['profit'].min():.2f}%")
        summary.append(f"  Profit max: {profit_df['profit'].max():.2f}%")
        summary.append(f"  Profit mean: {profit_df['profit'].mean():.2f}%")

    return "\n".join(summary)


def plot_counts_by_logger(df, output_dir):
    daily = df.groupby(["date", "logger"]).size().unstack(fill_value=0)
    if daily.empty:
        return None

    ax = daily.plot(kind="bar", stacked=True, figsize=(10, 5))
    ax.set_title("Daily log entries by logger")
    ax.set_xlabel("Date")
    ax.set_ylabel("Entries")
    plt.tight_layout()
    path = output_dir / "daily_entries_by_logger.png"
    plt.savefig(path)
    plt.close()
    return path


def plot_levels(df, output_dir):
    levels = df.groupby(["logger", "level"]).size().unstack(fill_value=0)
    if levels.empty:
        return None

    ax = levels.plot(kind="bar", figsize=(10, 5))
    ax.set_title("Log levels by logger")
    ax.set_xlabel("Logger")
    ax.set_ylabel("Count")
    plt.tight_layout()
    path = output_dir / "log_levels_by_logger.png"
    plt.savefig(path)
    plt.close()
    return path


def plot_trade_signals(trade_df, output_dir):
    if trade_df.empty:
        return None

    signal_counts = trade_df.groupby(["symbol", "signal_name"]).size().unstack(fill_value=0)
    if signal_counts.empty:
        return None

    ax = signal_counts.plot(kind="bar", figsize=(10, 5))
    ax.set_title("Trade signal distribution by symbol")
    ax.set_xlabel("Symbol")
    ax.set_ylabel("Count")
    plt.tight_layout()
    path = output_dir / "trade_signals_by_symbol.png"
    plt.savefig(path)
    plt.close()

    fig, ax2 = plt.subplots(figsize=(10, 4))
    trade_df["prob"].hist(bins=20, ax=ax2)
    ax2.set_title("Trade signal probability distribution")
    ax2.set_xlabel("Probability")
    ax2.set_ylabel("Frequency")
    plt.tight_layout()
    prob_path = output_dir / "trade_probabilities.png"
    plt.savefig(prob_path)
    plt.close()
    return [path, prob_path]


def plot_profit_trend(profit_df, output_dir):
    if profit_df.empty:
        return None

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(profit_df["timestamp"], profit_df["profit"], marker="o", label="Profit %")
    ax.plot(profit_df["timestamp"], profit_df["current"], marker="s", label="Current")
    ax.plot(profit_df["timestamp"], profit_df["baseline"], marker="^", label="Baseline")
    ax.set_title("Profit check trend over time")
    ax.set_xlabel("Time")
    ax.set_ylabel("Value")
    ax.legend(loc="best")
    plt.tight_layout()
    path = output_dir / "profit_trend.png"
    plt.savefig(path)
    plt.close()
    return path


def plot_error_summary(df, output_dir):
    errors = df[df["level"] == "ERROR"]
    if errors.empty:
        return None

    top_errors = errors["message"].value_counts().head(15)
    fig, ax = plt.subplots(figsize=(10, 6))
    top_errors.plot(kind="barh", ax=ax)
    ax.set_title("Top error messages")
    ax.set_xlabel("Occurrences")
    ax.set_ylabel("Error message")
    plt.tight_layout()
    path = output_dir / "top_errors.png"
    plt.savefig(path)
    plt.close()
    return path


def write_text_report(summary, output_dir):
    path = output_dir / "log_report_summary.txt"
    with path.open("w", encoding="utf-8") as handle:
        handle.write(summary)
    return path


def ensure_output_dir(output_dir):
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate a detailed log report with matplotlib visuals."
    )
    parser.add_argument(
        "--log-dir",
        default="logs",
        help="Path to the log directory (default: logs)",
    )
    parser.add_argument(
        "--output-dir",
        default="log_report",
        help="Directory to write report images and summary (default: log_report)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    output_dir = ensure_output_dir(args.output_dir)

    df = read_logs(args.log_dir)
    trade_df = extract_trade_signals(df)
    profit_df = extract_profit_checks(df)

    summary = build_summary(df, trade_df, profit_df)
    text_report = write_text_report(summary, output_dir)

    saved = []
    charts = [
        plot_counts_by_logger(df, output_dir),
        plot_levels(df, output_dir),
        plot_error_summary(df, output_dir),
        plot_profit_trend(profit_df, output_dir),
    ]
    saved.extend([p for p in charts if p])
    trade_plots = plot_trade_signals(trade_df, output_dir)
    if trade_plots:
        if isinstance(trade_plots, list):
            saved.extend(trade_plots)
        else:
            saved.append(trade_plots)

    print("Log report generated")
    print(f"Summary file: {text_report}")
    for path in saved:
        print(f"Saved chart: {path}")


if __name__ == "__main__":
    main()

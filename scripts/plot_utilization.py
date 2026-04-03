#!/usr/bin/env python3
"""Generate RX/TX utilization plots from the controller CSV logs."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def parse_args():
    parser = argparse.ArgumentParser(description="Plot SDN link utilization from CSV logs.")
    parser.add_argument(
        "--input",
        default="artifacts/logs/port_stats.csv",
        help="Path to the port_stats.csv file produced by the controller.",
    )
    parser.add_argument(
        "--output",
        default="artifacts/plots/utilization.png",
        help="Output PNG file path.",
    )
    parser.add_argument(
        "--title",
        default="Network Utilization Monitor",
        help="Plot title.",
    )
    parser.add_argument(
        "--switches",
        nargs="*",
        default=None,
        help="Optional list of switches to include, for example: s1 s2",
    )
    parser.add_argument(
        "--start-seconds",
        type=float,
        default=None,
        help="Optional lower bound on elapsed seconds to include in the plot.",
    )
    parser.add_argument(
        "--end-seconds",
        type=float,
        default=None,
        help="Optional upper bound on elapsed seconds to include in the plot.",
    )
    return parser.parse_args()


def load_frame(path, start_seconds=None, end_seconds=None):
    frame = pd.read_csv(path)
    if frame.empty:
        raise ValueError(f"No data found in {path}")
    frame["timestamp"] = pd.to_numeric(frame["timestamp"], errors="coerce")
    frame = frame.dropna(subset=["timestamp"]).copy()
    frame["elapsed_seconds"] = frame["timestamp"] - frame["timestamp"].min()
    if start_seconds is not None:
        frame = frame[frame["elapsed_seconds"] >= start_seconds].copy()
    if end_seconds is not None:
        frame = frame[frame["elapsed_seconds"] <= end_seconds].copy()
    if frame.empty:
        raise ValueError("No rows left after applying the elapsed-seconds filters.")
    frame["rx_util_pct"] = pd.to_numeric(frame["rx_util_pct"], errors="coerce").fillna(0.0)
    frame["tx_util_pct"] = pd.to_numeric(frame["tx_util_pct"], errors="coerce").fillna(0.0)
    frame["label"] = frame["switch"] + ":" + frame["port"] + "->" + frame["peer"]
    return frame


def plot_utilization(frame, output_path, title):
    unique_labels = frame["label"].drop_duplicates().tolist()
    color_map = {
        label: plt.cm.tab10(index % 10)
        for index, label in enumerate(unique_labels)
    }

    fig, axes = plt.subplots(2, 1, figsize=(14, 9), sharex=True)
    rx_ax, tx_ax = axes

    for label, group in frame.groupby("label"):
        group = group.sort_values("elapsed_seconds")
        color = color_map[label]
        rx_ax.plot(
            group["elapsed_seconds"],
            group["rx_util_pct"],
            label=label,
            linewidth=2,
            color=color,
        )
        tx_ax.plot(
            group["elapsed_seconds"],
            group["tx_util_pct"],
            label=label,
            linewidth=2,
            color=color,
        )

    rx_ax.set_title(f"{title} - RX utilization")
    tx_ax.set_title(f"{title} - TX utilization")
    rx_ax.set_ylabel("Utilization (%)")
    tx_ax.set_ylabel("Utilization (%)")
    tx_ax.set_xlabel("Elapsed time (seconds)")

    for axis in axes:
        axis.set_ylim(bottom=0)
        axis.grid(True, linestyle="--", alpha=0.4)
        axis.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8)

    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches="tight")


def main():
    args = parse_args()
    input_path = Path(args.input)
    output_path = Path(args.output)
    frame = load_frame(
        input_path,
        start_seconds=args.start_seconds,
        end_seconds=args.end_seconds,
    )

    if args.switches:
        frame = frame[frame["switch"].isin(args.switches)].copy()
        if frame.empty:
            raise ValueError("No rows left after applying the switch filter.")

    plot_utilization(frame, output_path, args.title)
    print(f"Saved utilization plot to {output_path}")


if __name__ == "__main__":
    main()

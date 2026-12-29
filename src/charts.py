"""Draw the README charts from results/. Run: python src/charts.py"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "charts"
EVENT, NORMAL, BAND, INK, MUTED, GRID = "#257de0", "#8a8984", "#e4e3de", "#0b0b0b", "#52514e", "#e8e7e2"
LABELS = {"event_end": "By the end of\nthe event", "day_7": "Within 7 days", "day_30": "Within 30 days"}


def clean(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#c3c2b7")
    ax.tick_params(length=0, colors=MUTED, labelsize=11)
    ax.set_axisbelow(True)


def curve():
    c = pd.read_csv(ROOT / "results" / "adoption_curve.csv")
    everything = c.event.iloc[0]      # the first rows are all events combined
    c = c[c.event == everything].pivot(index="day", columns="group", values="share_adopted")
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=160)
    for group, color in (("event day", EVENT), ("normal day", NORMAL)):
        ax.plot(c.index, c[group], color=color, lw=2.4, solid_capstyle="round")
        ax.text(30.5, c[group].iloc[-1], f"{group.capitalize()}s {c[group].iloc[-1]:.0f}%", color=INK, va="center",
                fontsize=11)
    ax.set(xlim=(0, 30), ylim=(0, 62), xticks=[0, 7, 14, 21, 30], yticks=[0, 20, 40, 60],
           xlabel="Days after the start")
    ax.set_yticks([0, 20, 40, 60], ["0", "20", "40", "60%"])
    ax.xaxis.label.set(color=MUTED, size=11)
    ax.grid(axis="y", color=GRID, lw=0.8)
    clean(ax)
    fig.suptitle(f"Share of waiting cats adopted, {everything.split()[1]} free adoption events", x=0.06, ha="left", fontsize=13, color=INK)
    fig.subplots_adjust(left=0.06, right=0.82, top=0.89, bottom=0.13)
    fig.savefig(OUT / "adoption_curve.png")


def ranges():
    r = pd.read_csv(ROOT / "results" / "combined.csv")
    r = r[r.rule == "corrected"].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, 3.8), dpi=160)
    for i, row in r.iterrows():
        y = len(r) - 1 - i
        ax.barh(y, row.placebo_high - row.placebo_low, left=row.placebo_low, height=0.42, color=BAND)
        ax.plot(row.gap, y, "o", ms=11, color=EVENT, mec="white", mew=2)
        ax.text(row.gap + 0.45, y, f"+{row.gap:.1f}", va="center", fontsize=12, color=INK)
    ax.plot([0, 0], [-0.5, 2.25], color="#c3c2b7", lw=1, zorder=0)
    ax.text(r.placebo_low[0], 2.32, "Range on ordinary days", fontsize=10, color=MUTED, va="bottom")
    ax.text(r.gap[0], 2.32, "Free adoption events", fontsize=10, color=MUTED, va="bottom", ha="center")
    ax.set_yticks([2, 1, 0], [LABELS[m] for m in r.measure])
    ax.set(xlim=(-8, 15), ylim=(-0.5, 2.7), xlabel="Difference in share adopted, in percentage points")
    ax.xaxis.label.set(color=MUTED, size=11)
    clean(ax)
    fig.subplots_adjust(left=0.15, right=0.97, top=0.97, bottom=0.17)
    fig.savefig(OUT / "event_vs_ordinary_days.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    curve()
    ranges()

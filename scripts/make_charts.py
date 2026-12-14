"""Exports README charts to assets/ in the FinReason palette (matplotlib).

Uses real results only. Without any, it draws the smoke results under a large
"SMOKE TEST — mock model, not a real result" label so the image can never pass as real.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from results_io import COLORS, ROOT, SYSTEMS, load_results  # noqa: E402

INK, MUTED, GRID = "#2a3f3f", "#5f6b66", "#e3eae5"
SMOKE = "SMOKE TEST — mock model, not a real result"
DISPLAY, MONO = "Space Grotesk", "JetBrains Mono"  # titles; numbers and ticks (body text is Inter)


def register_fonts() -> None:
    """Registers the bundled Inter, Space Grotesk and JetBrains Mono TTFs (assets/fonts, OFL)."""
    for f in sorted((ROOT / "assets" / "fonts").glob("*.ttf")):
        font_manager.fontManager.addfont(str(f))


def style(ax: plt.Axes) -> None:
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#c9d6cd")
    ax.tick_params(colors=MUTED, labelsize=9, labelfontfamily=MONO)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def main() -> None:
    real = load_results(include_smoke=False)
    res = real or load_results(include_smoke=True)
    smoke = not real
    register_fonts()
    plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "text.color": INK})
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)

    systems = [s for s in SYSTEMS if s in res]
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(systems) + 1.2), dpi=200)
    accs = [res[s]["metrics"]["accuracy"] for s in systems]
    ax.barh(systems[::-1], accs[::-1], color=[COLORS[SYSTEMS.index(s)] for s in systems][::-1], height=0.6)
    for y, a in enumerate(accs[::-1]):
        ax.text(a + 0.01, y, f"{a:.1%}", va="center", fontsize=9, color=INK, fontfamily=MONO)
    ax.set_xlim(0, 1.1)
    ax.set_xlabel("Accuracy on the 140-question eval set", color=MUTED, fontsize=9)
    style(ax)
    ax.grid(axis="y", visible=False)
    if smoke:
        ax.set_title(SMOKE, color="#8a6a14", fontsize=10, fontfamily=DISPLAY, fontweight="semibold", loc="left")
    fig.tight_layout()
    fig.savefig(out / "accuracy_by_system.png")
    plt.close(fig)

    timed = [s for s in systems if res[s]["metrics"]["cost_per_1k_usd"] > 0 and not res[s]["is_smoke"]]
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    if timed:
        for s in timed:
            m = res[s]["metrics"]
            ax.scatter(
                m["cost_per_1k_usd"], m["accuracy"], s=90, color=COLORS[SYSTEMS.index(s)], edgecolor="white", linewidth=1.5, zorder=3
            )
            ax.annotate(s, (m["cost_per_1k_usd"], m["accuracy"]), textcoords="offset points", xytext=(6, 6), fontsize=8, color=INK)
        ax.set_xlabel("Estimated cost per 1k questions (USD, assumed T4 price)", color=MUTED, fontsize=9)
        ax.set_ylabel("Accuracy", color=MUTED, fontsize=9)
        ax.set_ylim(0, 1)
    else:
        ax.text(0.5, 0.5, "Not run yet: needs timed GPU runs", ha="center", va="center", fontsize=12, color=MUTED, transform=ax.transAxes)
        ax.set_xticks([])
        ax.set_yticks([])
    style(ax)
    ax.set_title("Accuracy vs cost (up and left is better)", color=INK, fontsize=11, fontfamily=DISPLAY, fontweight="semibold", loc="left")
    fig.tight_layout()
    fig.savefig(out / "efficiency_frontier.png")
    plt.close(fig)
    print(f"charts written to {out} ({'smoke' if smoke else 'real'} results)")


if __name__ == "__main__":
    main()

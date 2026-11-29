"""Shared chart style, colours and saving.

Colours follow a colour-blind-validated categorical palette (fixed order, never cycled).
Several slots are below 3:1 contrast on white, so multi-series charts label their
series directly rather than relying on colour alone.
"""

import matplotlib as mpl
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

from . import config

# Categorical slots, in this order
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = SERIES[:5]

TEXT = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"
NEUTRAL = "#9c9c9c"          # reference lines, de-emphasised marks
NEGATIVE = "#ec4647"         # losses (red pole of the diverging pair)

# Diverging scale for gains and losses: red (loss) - grey (zero) - blue (gain)
DIVERGING = LinearSegmentedColormap.from_list(
    "loss_gain", ["#a8282a", NEGATIVE, "#efefef", "#338ced", "#1757ac"]
)


def set_style() -> None:
    sns.set_theme(style="whitegrid")


def report_style() -> None:
    """Quieter style for report charts: recessive grid and axes, text in neutral inks."""
    sns.set_theme(style="whitegrid")
    mpl.rcParams.update({
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT_SECONDARY,
        "axes.titlecolor": TEXT,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 26,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": TEXT_SECONDARY,
        "ytick.color": TEXT_SECONDARY,
        "text.color": TEXT,
        "lines.linewidth": 2,
        "legend.frameon": False,
        "axes.prop_cycle": mpl.cycler(color=SERIES),
    })


def subtitle(ax, text: str) -> None:
    """A one-line grey note under the chart title (units, period, caveats)."""
    ax.text(0, 1.01, text, transform=ax.transAxes, fontsize=10, color=TEXT_SECONDARY, va="bottom")


def label_line_end(ax, x, y, text: str, color: str, dx: float = 0, dy: float = 0) -> None:
    """Direct label at the end of a line, in text ink with a colour marker."""
    ax.plot([x], [y], marker="o", markersize=6, color=color, markeredgecolor="white", markeredgewidth=1.5, zorder=5)
    ax.annotate(text, (x, y), xytext=(6 + dx, dy), textcoords="offset points",
                va="center", fontsize=10, color=TEXT)


def save_chart(filename: str, fig=None) -> None:
    """Save the current (or given) figure to images/<filename> at print resolution."""
    config.IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    (fig or plt.gcf()).savefig(config.IMAGES_DIR / filename, dpi=300, bbox_inches="tight")

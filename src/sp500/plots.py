"""Shared chart style, colours and saving.

Dark theme, matching the Streamlit app and the Power BI report. Colours follow a
colour-blind-validated categorical palette stepped for a dark surface (fixed order, never
cycled). Multi-series charts label their series directly rather than relying on colour alone.
"""

import matplotlib as mpl
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

from . import config

# Categorical slots, in this order
SERIES = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = SERIES[:5]

SURFACE = "#191919"          # chart background
PANEL = "#222222"            # tiles and boxes drawn on the chart
TEXT = "#efefef"
TEXT_SECONDARY = "#9c9c9c"
GRID = "#303030"
NEUTRAL = "#9c9c9c"          # reference lines, de-emphasised marks
OTHER = "#474747"            # "everything else" fills
NEGATIVE = "#eb6263"         # losses (red pole of the diverging pair)

# Diverging scale for gains and losses: red (loss) - grey (zero) - blue (gain)
DIVERGING = LinearSegmentedColormap.from_list(
    "loss_gain", ["#a8282a", "#dc3c3d", "#383838", "#338ced", "#9dc8f7"]
)
# Sequential scale for magnitude (e.g. correlation): one hue, dark (low) to bright (high)
SEQUENTIAL = LinearSegmentedColormap.from_list("blue_seq", ["#1f2a3a", "#1d4f8c", "#338ced", "#9dc8f7"])

DARK_RC = {
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID,
    "axes.labelcolor": TEXT_SECONDARY,
    "axes.titlecolor": TEXT,
    "grid.color": GRID,
    "xtick.color": TEXT_SECONDARY,
    "ytick.color": TEXT_SECONDARY,
    "text.color": TEXT,
    "legend.labelcolor": TEXT,
    "patch.edgecolor": SURFACE,
    "axes.prop_cycle": mpl.cycler(color=SERIES),
}


def set_style() -> None:
    sns.set_theme(style="darkgrid")
    mpl.rcParams.update(DARK_RC)


def report_style() -> None:
    """Quieter style for report charts: recessive grid and axes, text in neutral inks."""
    set_style()
    mpl.rcParams.update({
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 26,
        "grid.linewidth": 0.8,
        "lines.linewidth": 2,
        "legend.frameon": False,
        "axes.axisbelow": True,
        "text.parse_math": False,
    })


def subtitle(ax, text: str) -> None:
    """A one-line grey note under the chart title (units, period, caveats)."""
    ax.text(0, 1.01, text, transform=ax.transAxes, fontsize=10, color=TEXT_SECONDARY, va="bottom")


def label_line_end(ax, x, y, text: str, color: str, dx: float = 0, dy: float = 0) -> None:
    """Direct label at the end of a line, in text ink with a colour marker."""
    ax.plot([x], [y], marker="o", markersize=6, color=color, markeredgecolor=SURFACE, markeredgewidth=1.5, zorder=5)
    ax.annotate(text, (x, y), xytext=(6 + dx, dy), textcoords="offset points",
                va="center", fontsize=10, color=TEXT)


def save_chart(filename: str, fig=None) -> None:
    """Save the current (or given) figure to images/<filename> at print resolution."""
    config.IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    (fig or plt.gcf()).savefig(config.IMAGES_DIR / filename, dpi=300, bbox_inches="tight", facecolor=SURFACE)

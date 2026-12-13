"""Shared vector drawings for A4 pages and standalone GitHub graphics."""

import matplotlib as mpl
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle, Circle

from study_data import OUT, de, AUTHOR

INK = "#102F46"
TEXT = "#28495A"
MUTED = "#496677"
TEAL = "#00776D"
BLUE = "#235C90"
RUST = "#B24920"
PALE = "#E2F3EE"
GRID = "#CCDBDF"
FOG = "#F1F6F7"
W, H = 510, 200


def style():
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "pdf.fonttype": 42,
            "text.color": INK,
            "axes.labelcolor": TEXT,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.edgecolor": GRID,
            "axes.linewidth": 0.7,
            "axes.unicode_minus": False,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "text.parse_math": False,
        }
    )


def canvas(fig, x, y):
    width, height = fig.get_size_inches() * 72
    ax = fig.add_axes([x / width, 1 - (y + H) / height, W / width, H / height])
    ax.set(xlim=(0, W), ylim=(H, 0))
    ax.set_axis_off()
    return ax


def label(ax, x, y, name, size=9, color=INK, bold=False, align="left"):
    ax.text(
        x,
        y,
        name,
        va="center",
        ha=align,
        fontsize=size,
        color=color,
        weight="bold" if bold else "normal",
    )


def key(ax, x, y, color, name, dashed=False):
    ax.plot([x, x + 15], [y, y], lw=2.2, color=color, ls="--" if dashed else "-")
    label(ax, x + 20, y, name, 8.5, TEXT)


def timeline(ax, d):
    label(ax, 0, 10, "Einpoliger Fehler an Knoten 32", 11, INK, True)
    label(ax, W, 10, "Basisnetz   /   Maximalfall", 8.5, MUTED, False, "right")
    for x, c, t in [
        (0, BLUE, "Relais 322"),
        (95, MUTED, "Schalterzeit"),
        (194, TEAL, "Zeitabstand"),
        (304, RUST, "Reservebefehl 265¹"),
    ]:
        ax.add_patch(Rectangle((x, 27), 9, 8, color=c, lw=0))
        label(ax, x + 14, 31, t, 8.3, TEXT)

    def pos(t):
        return 121 + 360 * t / 600

    for tick in range(0, 601, 100):
        x = pos(tick)
        ax.plot([x, x], [46, 158], lw=0.7, c=GRID)
        label(ax, x, 169, str(tick), 8, MUTED, False, "center")
    label(ax, W, 169, "ms", 8, MUTED, False, "right")
    for (name, row), title, y in zip(
        d.gaps.iterrows(),
        ["Ohne PV", "5 MVA · bisher", "5 MVA · angepasst"],
        [63, 102, 141],
    ):
        label(ax, 0, y, name, 10, TEAL, True)
        label(ax, 16, y, title, 8.5, INK)
        x0, x1, x2, x3 = [
            pos(1000 * t) for t in (0, row.trip_322_s, row.clear_s, row.trip_265_s)
        ]
        for left, right, c in [(x0, x1, BLUE), (x1, x2, MUTED), (x2, x3, PALE)]:
            ax.add_patch(Rectangle((left, y - 11), right - left, 22, color=c, lw=0))
        ax.plot([x2, x3], [y + 11, y + 11], lw=2, c=TEAL)
        ax.plot([x3, x3], [y - 13, y + 13], lw=2, c=RUST)
        label(
            ax, (x2 + x3) / 2, y, de(row.gap_s * 1000) + " ms", 10, TEAL, True, "center"
        )
        label(ax, x3 + 5, y, de(row.trip_265_s * 1000), 8.5, RUST, True)
    label(
        ax,
        0,
        191,
        "¹ Bei fortbestehendem Fehler. Nach der Öffnung sind mindestens "
        + de(d.limit)
        + " ms Abstand gefordert.",
        8.1,
        MUTED,
    )


def network(ax, d):
    label(ax, 0, 10, "Schutzorte im 20-kV-Netz", 11, INK, True)
    label(ax, W, 10, "Vereinfachtes Einlinienschema", 8.5, MUTED, False, "right")

    def wire(xs, ys, c=INK, lw=1.5):
        ax.plot(xs, ys, c=c, lw=lw, solid_capstyle="butt")

    wire([0, 47], [107, 107])
    wire([47, 47], [55, 161], INK, 3)
    label(ax, 0, 90, "Netz", 9, TEXT, True)
    label(ax, 47, 40, "39", 9, INK, True, "center")
    for y, cb, remote, lv, trafo, name in [
        (65, 265, 190, 14, 10, "A"),
        (151, 270, 223, 262, 48, "B"),
    ]:
        wire([47, 497], [y, y])
        label(ax, 63, y - 15, name, 9, INK, True)
        for x, number in [(390, remote), (497, lv)]:
            ax.add_patch(Circle((x, y), 3, color=INK))
            label(ax, x, y - 16, str(number), 9, INK, True, "center")
        for x in [430, 442]:
            ax.add_patch(
                Circle((x, y), 10, ec=INK, fc="white" if x == 430 else "none", lw=1.5)
            )
        label(ax, 436, y + 21, f"T{trafo}", 8, MUTED, False, "center")
    for x, y, k in [(101, 65, 265), (101, 151, 270), (247, 65, 322)]:
        ax.add_patch(Rectangle((x - 6, y - 6), 12, 12, fc=BLUE, ec="white", lw=0.8))
        label(ax, x, y - 16, f"Q{k}", 8.5, BLUE, True, "center")
    wire([178, 178], [65, 97], TEAL)
    ax.add_patch(Rectangle((143, 97), 70, 20, fc=PALE, ec=TEAL, lw=1))
    label(ax, 178, 107, "PV-Park", 9, TEAL, True, "center")
    for x, num in [(178, 34), (309, 32)]:
        ax.add_patch(Circle((x, 65), 3, color=INK))
        label(ax, x, 49, str(num), 9, INK, True, "center")
    wire([254, 306], [65, 65], TEAL, 2.4)
    label(ax, 280, 80, "L60", 8, TEAL, True, "center")
    label(ax, 498, 107, "0,4 kV", 8, MUTED, False, "right")
    label(
        ax,
        0,
        192,
        "Q = Leistungsschalter    /    T = Transformator    /    L = Leitung    /    Zwischenknoten ausgelassen",
        8,
        MUTED,
    )


def plot_area(ax, low, high, ticks, fmt):
    chart = ax.inset_axes([0.087, 0.174, 0.876, 0.585])
    chart.set_axisbelow(True)
    chart.grid(axis="y", color=GRID, linewidth=0.7)
    chart.set(ylim=(low, high))
    chart.set_yticks(ticks, [fmt(t) for t in ticks])
    chart.tick_params(labelsize=8.5, pad=5)
    return chart


def power_axis(ax, plot, ticks):
    plot.set_xlim(0, ticks[-1])
    plot.set_xticks(ticks, [de(x, 1) for x in ticks])
    label(ax, W / 2, 194, "PV-Scheinleistung in MVA", 8.5, MUTED, False, "center")


def split(ax, d):
    label(ax, 0, 10, "Anfangsstrom bei einem Fehler an Knoten 190", 11, INK, True)
    label(ax, W, 10, "Dreipolig   /   kA", 8.5, MUTED, False, "right")
    key(ax, 1, 31, TEAL, "Fehlerstelle")
    key(ax, 125, 31, BLUE, "Schalter 265", True)
    label(
        ax, W, 31, "Basisnetz · Maximalfall · Zeigermodell", 8.3, MUTED, False, "right"
    )
    p = plot_area(ax, 1.90, 2.22, np.arange(1.9, 2.21, 0.1), lambda n: de(n, 1))
    power_axis(ax, p, d.split.index)
    for col, c, ls, mark, off in [
        ("initial_fault_ka", TEAL, "-", "o", 9),
        ("initial_265_imax_ka", BLUE, "--", "s", -14),
    ]:
        v = d.split[col]
        p.plot(
            v.index, v, ls=ls, color=c, lw=2, marker=mark, markersize=5, clip_on=False
        )
        p.annotate(
            de(v[d.pv], 3),
            (d.pv, v[d.pv]),
            xytext=(0, off),
            textcoords="offset points",
            color=c,
            ha="center",
            weight="bold",
            fontsize=9,
        )


def sweep(ax, d):
    label(ax, 0, 10, "Kleinster Zeitabstand je Parkleistung", 11, INK, True)
    label(ax, W, 10, "Zeitabstand in ms", 8.5, MUTED, False, "right")
    key(ax, 1, 31, BLUE, "Bisherige Einstellung")
    key(ax, 138, 31, TEAL, "Angepasst")
    key(ax, 232, 31, MUTED, "Minimum aller Netzvarianten", True)
    p = plot_area(ax, 182, 355, [200, 240, 280, 320], de)
    power_axis(ax, p, d.split.index)
    for profile, c in [("existing", BLUE), ("adapted", TEAL)]:
        for df, ls in [(d.nominal, "-"), (d.scan, "--")]:
            v = df[df.profile == profile].groupby("pv_mva").min_gap_s.min() * 1000
            p.plot(v.index, v, c=c, ls=ls, lw=2 if ls == "-" else 1.15)
    p.axhline(d.limit, lw=1.25, color=RUST)
    p.text(0.1, d.limit + 5, "Studiengrenze", color=RUST, fontsize=8)


def equipment(ax, d):
    label(ax, 0, 10, "Dreipolige Fehler · 0 bis 7,5 MVA", 11, INK, True)
    label(ax, W, 10, "Anteil am Vergleichswert", 8.5, MUTED, False, "right")
    pairs = [
        ("cb_265", "ac", "Q265  ·  max. symm. Strom"),
        ("cb_270", "ac", "Q270  ·  max. symm. Strom"),
        ("cb_322", "ac", "Q322  ·  max. symm. Strom"),
        ("bus_39", "peak", "Schiene 39  ·  Stoßstrom"),
        ("cable_60", "energy", "L60  ·  Leiter-I²t"),
    ]
    for j, (item, metric, name) in enumerate(pairs):
        row = d.duty_max(item, metric)
        y = 41 + j * 29
        label(ax, 0, y, name, 9, TEXT)
        for fraction, color in [(1, FOG), (row.ratio, BLUE if j < 3 else TEAL)]:
            ax.add_patch(Rectangle((150, y - 6), 302 * fraction, 12, fc=color, lw=0))
        label(ax, W, y, de(100 * row.ratio, 1) + " %", 9, INK, True, "right")
    ax.plot([452, 452], [30, 168], lw=1, c=RUST)
    label(ax, 150, 184, "0 %", 8, MUTED)
    label(ax, 452, 184, "100 %", 8, RUST, False, "center")


def boundaries(ax, d):
    label(ax, 0, 10, "Erste Überschreitung je Kriterium", 11, INK, True)
    label(ax, W, 10, "Lastfaktor 0,1   /   PV in MVA", 8.5, MUTED, False, "right")
    for x, c, u in [(443, BLUE, 1), (507, TEAL, 1.02)]:
        label(ax, x, 38, de(u, 2) + " pu", 9, c, True, "right")
    label(ax, 0, 38, "Spannung an Knoten 39", 9, MUTED)

    def position(power):
        return 155 + power * 14

    for v in range(0, 17, 4):
        x = position(v)
        ax.plot([x, x], [53, 178], color=GRID, lw=0.7)
        label(ax, x, 190, de(v), 8.5, MUTED, False, "center")
    for i, (name, metric) in enumerate(
        [
            ("Knoten 34 > 1,05 pu", "mv_max"),
            ("Q265 · Reserve / 280 A", "load_265"),
            ("Leitung 59 > 100 %", "line"),
            ("Q265 · Anregung / 350 A", "pickup_265"),
        ]
    ):
        y = 67 + 32 * i
        label(ax, 0, y, name, 9, TEXT)
        for u, offset, c, x, marker in [
            (1, -4, BLUE, 443, "o"),
            (1.02, 4, TEAL, 507, "s"),
        ]:
            power = d.crossing(u, metric).pv_mva
            ax.plot([position(0), position(power)], [y + offset] * 2, color=c, lw=1.6)
            ax.plot(position(power), y + offset, marker=marker, color=c, ms=5)
            label(ax, x, y, de(power, 2), 9, c, True, "right")


def export_current(ax, d):
    label(ax, 0, 10, "Betriebsstrom an Q265", 11, INK, True)
    label(ax, W, 10, "Lastfaktor 0,1   /   A", 8.5, MUTED, False, "right")
    p = plot_area(ax, 0, 420, [0, 100, 200, 280, 350], de)
    power_axis(ax, p, range(0, 17, 2))
    for u, x, c, ls in [(1, 1, BLUE, "-"), (1.02, 138, TEAL, "--")]:
        key(ax, x, 31, c, "Knoten 39 · " + de(u, 2) + " pu", ls == "--")
        part = d.operating.query("source_pu==@u and load==0.1").sort_values("pv_mva")
        p.plot(part.pv_mva, part.i_265_a, color=c, lw=1.7, ls=ls)
    for value, name, c in [
        (280, "25 % Lastreserve", MUTED),
        (350, "Phasenanregung", RUST),
    ]:
        p.axhline(value, lw=1.1, color=c)
        p.text(0.3, value + 10, name, fontsize=8, color=c)


DRAWINGS = {
    "betriebsgrenzen": boundaries,
    "q265": export_current,
    "staffelung": timeline,
    "netz": network,
    "stromteilung": split,
    "pv_scan": sweep,
    "beanspruchung": equipment,
}


def render(d):
    directory = OUT / "figures"
    directory.mkdir(exist_ok=True, parents=True)
    for name, draw in DRAWINGS.items():
        fig = Figure(figsize=(W / 72, H / 72), dpi=72)
        draw(canvas(fig, 0, 0), d)
        fig.savefig(
            directory / (name + ".png"),
            dpi=240,
            facecolor="white",
            metadata={"Author": AUTHOR},
        )
        fig.clear()

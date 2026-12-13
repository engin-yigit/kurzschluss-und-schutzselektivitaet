"""Render the two German reports from one validated result set."""

import re

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle

import figures as g
from study_data import AUTHOR, DATE, OUT, LONG, SHORT, de, require

W, H = 595, 842
X = 42
TITLE = "Kurzschluss und Schutzselektivität"


class Page:
    """Place type and vector drawings in points measured from the top left."""

    def __init__(self, section, title, index, total):
        self.fig = Figure(figsize=(W / 72, H / 72), dpi=72)
        self.renderer = FigureCanvasAgg(self.fig).get_renderer()
        self.text(X, 31, "MODELLSTUDIE    /    20 kV", 9, g.TEAL, True)
        self.text(552, 31, section.upper(), 9, g.MUTED, True, "right")
        self.box(49, 1, g.TEAL)
        self.text(X, 66, title, 21, g.INK, True)
        self.box(790, 0.8, g.GRID)
        self.text(X, 803, AUTHOR + "    /    " + DATE, 8.5, g.MUTED)
        self.text(
            552,
            803,
            f"{TITLE}     •     {index} / {total}",
            8.5,
            g.MUTED,
            False,
            "right",
        )

    def box(self, y, h, color):
        self.fig.add_artist(
            Rectangle(
                (X / W, 1 - (y + h) / H),
                510 / W,
                h / H,
                transform=self.fig.transFigure,
                fc=color,
                lw=0,
            )
        )

    def width(self, s, size, bold=False):
        prop = FontProperties(size=size, weight="bold" if bold else "normal")
        return self.renderer.get_text_width_height_descent(s, prop, False)[0]

    def text(self, x, y, s, size=10, color=g.TEXT, bold=False, align="left", limit=513):
        require(self.width(s, size, bold) <= limit, f"Line too wide: {s}")
        self.fig.text(
            x / W,
            1 - y / H,
            s,
            va="top",
            ha=align,
            fontsize=size,
            color=color,
            weight="bold" if bold else "normal",
        )

    def paragraph(self, y, end, s, size=10, color=g.TEXT):
        line = ""
        # Keep numbers and their units together when wrapping lines.
        words = re.findall(r"\S*\d (?:kA²s|kA|A|kV|MVA|ms|s|pu|%)(?=\W|$)\S*|\S+", s)
        for word in words:
            longer = (line + " " + word).strip()
            if self.width(longer, size) > 504:
                self.text(X, y, line, size, color)
                y += size * 1.48
                line = word
            else:
                line = longer
        require(y + size <= end, f"Paragraph ends at {y + size} > {end}: {s}")
        self.text(X, y, line, size, color)

    def sub(self, y, s):
        self.text(X, y, s, 12, g.INK, True)

    def table(self, y, widths, head, rows, h=24):
        require(sum(widths) == 510, "Table width")
        for i, row in enumerate([head, *rows]):
            self.box(y, h, g.PALE if i == 0 else (g.FOG if i % 2 == 0 else "white"))
            x = X
            for j, (value, width) in enumerate(zip(row, widths, strict=True)):
                self.text(
                    x + 7 if j == 0 else x + width - 7,
                    y + (h - 9) / 2,
                    value,
                    8.8,
                    g.TEAL if i == 0 else g.INK,
                    i == 0,
                    "left" if j == 0 else "right",
                    width - 12,
                )
                x += width
            y += h
        self.box(y, 0.6, g.GRID)

    def draw(self, y, fn, d):
        fn(g.canvas(self.fig, X, y), d)

    def source(self, s):
        self.text(X, 766, "Belege    /    " + s, 8, g.MUTED)


def brief(p, d):
    p.paragraph(
        107,
        175,
        "Mit dem 5-MVA-PV-Park bleibt der Überstromschutz im Modell selektiv. Bei einem Fehler hinter dem Park öffnet Q322, bevor der Reserveschutz Q265 einen Auslösebefehl gibt.",
        11.4,
        g.INK,
    )
    p.draw(185, g.timeline, d)
    p.sub(410, "Wie viel Zeit bleibt dem Hauptschutz?")
    p.paragraph(
        435,
        502,
        f"Der Erdschluss an Knoten 32 bestimmt den kleinsten Zeitabstand im Basisnetz. Bei 5 MVA bleiben nach dem Öffnen von Q322 noch {d.gap('B')} ms bis zum möglichen Befehl von Q265. Ein kleinerer Zeitmultiplikator an Q322 vergrößert den Abstand auf {d.gap('C')} ms.",
    )
    p.table(
        506,
        [222, 97, 96, 95],
        ["Zeitabstand", "Bisher", "Angepasst", "Gefordert"],
        [
            [
                "Basisnetz bei 5 MVA",
                d.gap("B") + " ms",
                d.gap("C") + " ms",
                de(d.limit) + " ms",
            ],
            [
                "Minimum über alle Prüfpunkte²",
                de(d.worst.existing) + " ms",
                de(d.worst.adapted) + " ms",
                de(d.limit) + " ms",
            ],
        ],
    )
    p.text(
        X,
        585,
        "² In den maßgebenden Varianten erreichen beide Relais die Kennliniengrenze M = 20.",
        8.3,
        g.MUTED,
    )
    p.sub(605, "Wann begrenzt der Betrieb die Einspeisung?")
    p.paragraph(
        626,
        690,
        f"In der Hauptstudie bis 7,5 MVA sind alle Kriterien erfüllt. Bei geringer Last und 1,02 pu an Knoten 39 überschreitet die Spannung an Knoten 34 erstmals bei {de(d.crossing(1.02, 'mv_max').pv_mva, 2)} MVA die Grenze. Bei 1,00 pu fällt zuerst die Lastreserve von Q265 unter 25 % ({de(d.crossing(1, 'load_265').pv_mva, 2)} MVA).",
    )
    p.paragraph(
        688,
        754,
        f"Ohne Fehler regt Q265 erstmals bei {de(d.starts(1).iloc[0].pv_mva, 2)} MVA (1,00 pu) bzw. {de(d.starts(1.02).iloc[0].pv_mva, 2)} MVA (1,02 pu) an. Leitung 59 ist dann bereits überlastet und bei anhaltender Rückspeisung kann Q265 öffnen. Die Fehlerstaffelung bleibt bis 16 MVA erhalten, sofern die Zeitgeber bei null starten. Die Ergebnisse sind keine Anschluss- oder Einstellfreigabe.",
        9.6,
    )
    p.source("Fachbericht, S. 3–6")


def scope(p, d):
    p.paragraph(
        108,
        172,
        "Ein PV-Park speist zwischen zwei Schutzstellen ein. Wie verändert sich dadurch der Strom am vorgelagerten Relais und bleibt dem nachgeordneten Schalter genügend Zeit, den betroffenen Abschnitt zu trennen?",
        10.7,
    )
    p.draw(181, g.network, d)
    p.sub(403, "Abgänge und Schutzzonen")
    p.paragraph(
        427,
        508,
        "Das Modell übernimmt aus dem Referenznetz MV Oberrhein zwei radiale Abgänge mit 68 Leitungen und zwei Ortsnetztransformatoren. Die übrigen Lasten liegen auf der Mittelspannungsseite. An die Stelle der ursprünglichen Erzeugung tritt ein PV-Park an Knoten 34. Am Anfang der Leitung 60 schützt der zusätzliche Leistungsschalter Q322 den Abschnitt hinter dem Park.",
    )
    p.paragraph(
        517,
        596,
        "Q265 schützt den Anfang von Abgang A und übernimmt an den 19 Fehlerorten hinter Q322 den Reserveschutz. Q270 schützt den Nachbarabgang B. Für alle 68 Fehlerorte in beiden Abgängen wird geprüft, ob der zuständige Schalter rechtzeitig öffnet und ob ein anderer Schalter ungewollt auslöst.",
    )
    p.sub(610, "Ergebnis für das untersuchte Netz")
    p.paragraph(
        636,
        747,
        f"Beim maßgebenden Erdschluss an Knoten 32 bleibt der Zeitabstand in beiden Studien über der gewählten Grenze von {de(d.limit)} ms. Mit einer schnelleren Hauptstufe an Q322 steigt der kleinste Abstand von {de(d.worst.existing)} ms auf {de(d.worst.adapted)} ms. Bei hoher Rückspeisung kann Q265 allerdings auch ohne Fehler anregen. Welche Betriebsgrenze vorher greift, hängt vom Spannungssollwert an Knoten 39 ab.",
        10.6,
    )
    p.source("pandapower 3.3.0, Referenznetz MV Oberrhein")


def currents(p, d):
    p.paragraph(
        106,
        170,
        "Die Tabelle zeigt für den 5-MVA-Park im Basisnetz, an welchen der 71 Knoten der Anfangskurzschlusswechselstrom Ik″ bei metallischen Fehlern am kleinsten und am größten ist. Im Minimalfall lässt pandapower den Umrichterbeitrag unberücksichtigt.",
    )
    rows = []
    for voltage in [20, 0.4]:
        for fault, title in [("3ph", "dreipolig"), ("1ph", "gegen Erde")]:
            group = d.extreme.query(
                "pv_mva==@d.pv and vn_kv==@voltage and fault==@fault and mode==extreme"
            ).set_index("mode")
            values = [de(voltage, 0 if voltage == 20 else 1) + " kV, " + title]
            for mode in ["min", "max"]:
                current = group.at[mode, "ikss_ka"]
                values.extend(
                    [de(current, 1 if current >= 10 else 3), de(group.at[mode, "bus"])]
                )
            rows.append(values)
    p.table(
        175,
        [155, 105, 73, 104, 73],
        ["Ebene und Fehler", "Min. in kA", "Knoten", "Max. in kA", "Knoten"],
        rows,
    )
    p.paragraph(
        311,
        381,
        f"Beim Erdschluss an Knoten 190 im Maximalfall mit 5 MVA addiert pandapower 3.3.0 den Betrag des PV-Beitrags im Mitsystem und liefert {de(d.earth.ikss_ka, 3)} kA. Das Zeigermodell ergibt anfangs {de(d.earth.initial_fault_ka, 3)} kA, weil es auch Phasenlage und Erdrückweg berücksichtigt.",
    )
    p.draw(390, g.split, d)
    p.sub(616, "Mehr Strom am Fehlerort, weniger am Relais")
    v = d.split
    p.paragraph(
        642,
        749,
        f"Beim dreipoligen Kurzschluss an Knoten 190 steigt der Anfangsstrom mit dem 5-MVA-Park von {de(v.at[0, 'initial_fault_ka'], 3)} auf {de(v.at[d.pv, 'initial_fault_ka'], 3)} kA. Weil der Park einen Teil des Fehlerstroms liefert, sinkt der Strom an Q265 auf {de(v.at[d.pv, 'initial_265_imax_ka'], 3)} kA. Dieser lokale Strom reicht weiterhin aus, um das Relais anzuregen.",
        10.6,
    )
    p.source("pandapower 3.3.0, DIN EN 60909-0:2016-12, IEC 60909-0:2016")


def grading(p, d):
    p.paragraph(
        108,
        172,
        "Variante A beschreibt den Betrieb ohne PV, Variante B den 5-MVA-Park bei gleichen Einstellungen. In Variante C ändert sich nur der Zeitmultiplikator (TMS) von Q322. Die Ansprechwerte sind Primärströme, wobei 3I₀ den Betrag des Summenstroms bezeichnet.",
    )
    rows = [
        [
            f"Q{k}",
            de(v["phase_a"]),
            de(v["earth_a"]),
            de(v["tms"], 2),
            de(v.get("adapted_tms", v["tms"]), 2),
        ]
        for k, v in d.rules["relays"].items()
    ]
    p.table(
        179,
        [100, 100, 95, 118, 97],
        ["Schalter", "Phase in A", "3I₀ in A", "TMS A und B", "TMS C"],
        rows,
    )
    p.sub(299, "Normal inverse Kennlinie")
    p.paragraph(
        324,
        398,
        "Oberhalb des Ansprechwerts gilt t = 0,14 · TMS / (M^0,02 − 1) in Sekunden, wobei das Stromvielfache M auf 20 begrenzt ist. Jeder Kanal integriert den Zeitanteil zunächst 50 ms mit dem Anfangsstrom, danach mit dem Dauerstrom. Der erste Befehl entscheidet.",
    )
    p.draw(407, g.timeline, d)
    p.sub(634, "Was der Zeitabstand misst")
    p.paragraph(
        658,
        751,
        f"In Variante B öffnet Q322 einschließlich 80 ms Schalterzeit nach rund {de(1000 * d.gaps.at['B', 'clear_s'])} ms. Bei fortbestehendem Fehler würde Q265 nach rund {de(1000 * d.gaps.at['B', 'trip_265_s'])} ms den Befehl geben. Aus den ungerundeten Zeiten ergibt sich ein Abstand von {d.gap('B')} ms bei einer Studiengrenze von {de(d.limit)} ms. Bei Fehlern in Abgang B wird geprüft, ob die Rückspeisung über Q265 eine Fehlauslösung in Abgang A verursacht.",
    )
    p.source("ABB REF601, Abschn. 4.7, IEC 60255-151")


def sensitivity(p, d):
    p.paragraph(
        107,
        173,
        f"In der Hauptstudie erfüllt der Schutz an allen 151 Prüfpunkten von 0 bis 7,5 MVA die Kriterien. Im Basisnetz sinkt der Abstand bei bisheriger Einstellung von {d.gap('B')} ms bei 5 MVA auf {de(d.end_gap)} ms bei 7,5 MVA. Die gestrichelten Linien zeigen die Minima über alle Netzvarianten.",
    )
    p.draw(180, g.sweep, d)
    p.paragraph(
        392,
        458,
        f"Weil beide Relais in den maßgebenden Varianten M = 20 erreichen, bleiben die Minima bei {de(d.worst.existing)} und {de(d.worst.adapted)} ms konstant. Ohne Begrenzung der Kennlinie sinkt das erste Minimum auf 249 ms. Die Tabelle zeigt den Erdschluss im Maximalfall bei bisheriger Einstellung.",
    )
    p.table(
        461,
        [156, 105, 125, 124],
        ["Netz min / max, MVA", "Fehlerort", "Basis-Z₀, ms", "Alle Z₀, ms"],
        [[pair, "32", gap, all_z] for pair, gap, all_z in d.strength_rows()],
        21,
    )
    p.sub(557, "Einfluss des Erdrückwegs bei 120 / 180 MVA")
    p.paragraph(
        580,
        638,
        f"Beim Erdschluss an Knoten 190 im Minimalfall rechnet pandapower ohne PV-Beitrag. Mit 5 MVA PV liefert das Zeigermodell anfangs {de(d.z.initial_fault_ka.min(), 3)} bis {de(d.z.initial_fault_ka.max(), 3)} kA. Die Tabelle zeigt die pandapower-Ströme für Knoten 190 sowie die Zeitabstände an Knoten 32 im Maximalfall bei 5 MVA und bisheriger Einstellung.",
        9.3,
    )
    p.table(
        638,
        [146, 88, 94, 88, 94],
        ["Z₀ variiert", "−30 %, kA", "Abstand, ms", "+30 %, kA", "Abstand, ms"],
        list(d.zero_rows()),
        20,
    )
    p.text(
        X,
        746,
        f"Steigt nur das Trafo-Z₀ von 70 % auf 130 %, sinkt Ik″ an Knoten 14 von {de(d.lv_z.at[0.7], 1)} auf {de(d.lv_z.at[1.3], 1)} kA (Erdschluss, max., 5 MVA).",
        8.3,
    )
    p.source("Daten und Methodik im Repository")


def operating_limits(p, d):
    p.paragraph(
        108,
        173,
        "Welche Betriebsgrenze wird oberhalb von 7,5 MVA zuerst überschritten? Die Zusatzstudie kombiniert 65 Parkleistungen bis 16 MVA in Schritten von 0,25 MVA mit zwei Spannungen an Knoten 39 und zwei Lastfaktoren. In allen 260 Lastflüssen speist der Park mit cos φ = 1 ohne Blindleistungsregelung ein.",
    )
    p.draw(178, g.boundaries, d)
    p.sub(398, "Welche Rolle spielt die Spannung an Knoten 39?")
    p.paragraph(
        421,
        482,
        "Bei geringer Last (Faktor 0,1) und 1,02 pu überschreitet zuerst Knoten 34 die Spannungsgrenze. Bei 1,00 pu fällt zuerst die Lastreserve von Q265 unter 25 %. Die Tabelle zeigt je Kriterium die letzte Parkleistung innerhalb und die erste oberhalb der Grenze.",
    )
    p.table(
        485,
        [210, 150, 150],
        ["Kriterium", "1,00 pu (MVA)", "1,02 pu (MVA)"],
        [
            [title, *(d.interval(u, key) for u in d.voltages)]
            for key, title in [
                ("mv_max", "Knoten 34 über 1,05 pu"),
                ("load_265", "Q265 unter 25 % Lastreserve"),
                ("line", "Leitung 59 über 100 %"),
                ("pickup_265", "Q265 über 350 A (Phasenanregung)"),
            ]
        ],
        23,
    )
    p.sub(619, "Bei Lastfaktor 0,6 zählt der Ausgangszustand")
    p.paragraph(
        644,
        750,
        f"Q265 regt bei keinem der beiden Sollwerte an. Bei 1,02 pu sind alle Betriebskriterien erfüllt, während bei 1,00 pu schon ohne PV {de(d.initial_current, 1)} A durch Q270 fließen. An allen 65 Prüfpunkten liegt der Strom über der Reservegrenze von 240 A und unter dem Ansprechwert von 300 A. Dieser wurde bei 1,02 pu ohne PV festgelegt und für 1,00 pu beibehalten.",
    )
    p.source("Daten und Methodik im Repository")


def pickup(p, d):
    p.paragraph(
        108,
        170,
        f"Oberhalb von 280 A fehlt Q265 die geforderte Lastreserve, weil 1,25 · I dann 350 A übersteigt. Die ungerichtete Phasenstufe regt erst bei I > 350 A an. An allen {int(d.operating.pickup_265.sum())} Punkten mit Anregung fließt Wirkleistung ins Netz zurück und Leitung 59 ist bereits überlastet.",
    )
    p.draw(175, g.export_current, d)
    p.sub(386, "Mögliche Abschaltung ohne Kurzschluss")
    p.paragraph(
        410,
        462,
        "Die Tabelle setzt konstanten Strom voraus. Nahe 350 A können Gerätetoleranzen und Messabweichungen die Befehlszeit stark verändern oder die Anregung verhindern.",
    )
    rows = []
    for u in d.voltages:
        for r in d.starts(u).iloc[[0, -1]].itertuples():
            rows.append(
                [
                    de(u, 2),
                    de(r.pv_mva, 2),
                    de(r.i_265_a),
                    de(r.trip_265_s, 0 if r.trip_265_s >= 100 else 1),
                ]
            )
    p.table(
        457,
        [112, 132, 131, 135],
        ["U39 in pu", "Parkleistung in MVA", "Strom Q265 in A", "Befehlszeit in s"],
        rows,
        21,
    )
    p.text(X, 572, "Die Öffnung folgt jeweils 80 ms später.", 9, g.MUTED)
    p.sub(597, "Dreipoliger Kurzschluss in Abgang B")
    p.paragraph(
        619,
        677,
        "Der PV-Strom fließt über Q265 zu Knoten 39 und übersteigt in den ersten 50 ms erstmals bei 11,25 MVA die Schwelle von 350 A, ab 12,25 MVA auch danach. Bei 16 MVA öffnet Q270 spätestens nach 0,592 s, während Q265 bei fortbestehendem Fehler erst nach 5,52 s den Befehl gäbe.",
        9.6,
    )
    p.sub(683, "Staffelung in Abgang A")
    p.paragraph(
        704,
        757,
        f"Die Zusatzstudie umfasst bei 65 Parkleistungen {de(len(d.extra))} Fälle mit je 68 Fehlerorten. An den 19 Orten hinter Q322 bleiben mindestens {de(d.worst.existing)} ms, nach Anpassung {de(d.worst.adapted)} ms. Alle Zeitgeber starten bei null. Eine vorherige Anregung könnte die Reserve verkürzen.",
        9.6,
    )
    p.source("Daten und Methodik im Repository")


def duty(p, d):
    p.paragraph(
        107,
        177,
        "Die überschlägige Prüfung umfasst alle 151 Parkleistungen der Hauptstudie von 0 bis 7,5 MVA. Für den Vergleich mit dem Ausschaltvermögen zählt an jedem Schalter der größere der beiden symmetrischen Phasenströme zu Beginn des Fehlers und im Dauerzustand.",
    )
    p.draw(186, g.equipment, d)
    rows = []
    for item, metric, name, unit, digits, limit_digits in [
        ("cb_270", "ac", "Q270, Wechselstrom", "kA", 3, 0),
        ("cb_270", "peak", "Q270, Stoßstrom", "kA", 1, 0),
        ("bus_39", "peak", "Schiene 39, Stoßstrom", "kA", 1, 0),
        ("bus_39", "energy", "Schiene 39, I²t", "kA²s", 2, 0),
        ("cable_60", "energy", "Leitung 60, Leiter-I²t", "kA²s", 3, 1),
    ]:
        r = d.duty_max(item, metric)
        rows.append(
            [name, de(r.bus), de(r.maximum, digits), de(r.limit, limit_digits), unit]
        )
    p.table(
        393,
        [181, 70, 94, 98, 67],
        ["Dreipoliger Fehler", "Knoten", "Maximum", "Vergleich", "Einheit"],
        rows,
        23,
    )
    p.sub(555, "Grenzen des Vergleichs")
    p.paragraph(
        580,
        658,
        "Alle geprüften Werte bleiben unter den Kataloggrenzen. Für die Schiene 39 sind 0,50 s Abschaltzeit angesetzt, weil der Einspeiseschutz im Modell fehlt. Bei Leitung 60 zählt nur die netzseitige Hauptabschaltung. Der Kabelschirm und das Leiter-I²t bei Reserveabschaltung bleiben offen.",
    )
    r = d.duty_max("cb_270", "ac", "1ph")
    p.paragraph(
        657,
        751,
        f"Bei einpoligen Fehlern wird nur der symmetrische Schalterstrom verglichen, der an Q270 bis zu {de(r.maximum, 3)} kA erreicht. Stoßstrom und thermische Beanspruchung bleiben hier offen. Der Vergleich umfasst die modellierten Knoten ohne zusätzliche Fehler an den Schalterklemmen. Für die Schalterauswahl fehlen der Strom einschließlich Gleichanteil bei Kontakttrennung und die wiederkehrende Spannung.",
    )
    p.source("ABB VD4 und UniGear ZS1, BAYKA NA2XS2Y")


def verification(p, d):
    p.sub(114, "Handrechnung für Knoten 190")
    p.paragraph(
        139,
        207,
        "Ohne PV führt ein einziger Strompfad von Knoten 39 zu Knoten 190. Die Gesamtimpedanz Z ergibt sich aus der komplexen Netzimpedanz und den Impedanzen der drei Leitungsgruppen. Für einen dreipoligen Kurzschluss gilt Ik″ = c · Un / (√3 · |Z|) mit Un = 20 kV und Spannungsfaktor c.",
    )
    p.table(
        214,
        [136, 74, 120, 180],
        ["Grenzfall", "c", "|Z| in Ω", "Ik″ (Handrechnung) in kA"],
        [
            [name, de(r.c, 2), de(r.z_ohm, 3), de(r.hand_ka, 3)]
            for name, r in zip(
                ["Minimum", "Maximum"],
                d.hand.loc[["min", "max"]].itertuples(),
                strict=True,
            )
        ],
    )
    p.paragraph(
        305,
        380,
        "Die Ergebnisse der Handrechnung und von pandapower sind praktisch identisch (Abweichung unter 0,01 %). Die Prüfgrenze liegt bei 1 %. Eine separate Komponentenrechnung prüft die Kurzschlussströme und die Strombilanz. Da beide Verfahren dieselben Eingaben verwenden, erkennen sie eine falsche Annahme zur Erdung nicht.",
    )
    p.sub(390, "Hauptstudie von 0 bis 7,5 MVA bei 1,02 pu")
    p.paragraph(
        416,
        484,
        f"Bei den Lastfaktoren 0,1 und 0,6 liegen die Mittelspannungen in den {de(len(d.loads))} Lastflüssen zwischen {de(d.loads.mv_min_pu.min(), 3)} und {de(d.loads.mv_max_pu.max(), 3)} pu. Die Leitungen sind höchstens zu {de(d.loads.line_max_percent.max(), 1)} % ausgelastet, die Transformatoren zu {de(d.loads.trafo_max_percent.max(), 1)} %. Alle Betriebspunkte halten die gewählten Grenzen ein.",
    )
    p.paragraph(
        489,
        553,
        f"Der Hauptschutz schaltet die Netzseite spätestens nach {de(d.scan.max_clear_s.max(), 2)} s ab und bleibt damit unter der Grenze von 1,50 s. Der späteste Reservebefehl erfolgt nach {de(d.scan.max_backup_command_s.max(), 2)} s, sodass die Reserve auch mit 80 ms Schalterzeit innerhalb von 2,00 s öffnet.",
    )
    p.sub(565, "Grenzen der Modellstudie")
    p.paragraph(
        590,
        669,
        "Erdung, Nullimpedanzen, Relaiswerte und Schalterzeiten sind Annahmen. Für ein reales Netz sind auch Wandlerdaten und Wechselrichterregelung zu prüfen. Da der Park nach dem Öffnen des Abgangsschalters weiter einspeisen kann, ist seine Trennung durch den Entkupplungsschutz gesondert nachzuweisen. Der lokale Niederspannungsschutz fehlt im Modell.",
    )
    p.paragraph(
        675,
        752,
        "Offen bleiben zweipolige Fehler, die Koordination mit Niederspannungssicherungen, dynamische Vorgänge, Lichtbögen, Distanz- und Differentialschutz. Die Ergebnisse gelten für die untersuchten Punkte und liefern weder einen Normkonformitätsnachweis noch eine Anschluss- oder Einstellfreigabe.",
        9.6,
        g.MUTED,
    )
    p.source("Daten und Methodik im Repository")


def render(d):
    directory = OUT / "reports"
    directory.mkdir(exist_ok=True, parents=True)
    sections = [
        ("Netz und Ergebnis", TITLE, scope),
        ("Kurzschluss", "Fehlerstrom und Zweigstrom", currents),
        ("Schutz", "Zeitstaffelung im Basisnetz", grading),
        ("Sensitivität", "Parkleistung und Nullimpedanz", sensitivity),
        (
            "Zusatzstudie, Betrieb",
            "Betriebsgrenzen bei Rückspeisung",
            operating_limits,
        ),
        ("Zusatzstudie, Schutz", "Q265 bei Rückspeisung und Kurzschluss", pickup),
        ("Betriebsmittel", "Strom und thermische Belastung", duty),
        ("Validierung", "Rechenkontrolle und Grenzen", verification),
    ]
    for name, kind, pages in [
        (SHORT, "Kurzfassung", [("Kurzfassung", TITLE, brief)]),
        (LONG, "Fachbericht", sections),
    ]:
        meta = {
            "Title": TITLE + " – " + kind,
            "Author": AUTHOR,
            "Creator": "Matplotlib",
            "CreationDate": None,
            "ModDate": None,
            "Subject": "Modellstudie im 20-kV-Netz mit PV-Park",
            "Keywords": "pandapower, Kurzschluss, Selektivität",
        }
        with PdfPages(directory / name, metadata=meta) as pdf:
            for index, (section, title, draw) in enumerate(pages, 1):
                page = Page(section, title, index, len(pages))
                draw(page, d)
                pdf.savefig(page.fig)
                page.fig.clear()

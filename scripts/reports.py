"""Render the two German reports from one validated result set."""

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
        for word in s.split():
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
        109,
        166,
        "Bleibt der Überstromschutz mit einem 5-MVA-PV-Park selektiv? Im untersuchten Netz reicht die bisherige Einstellung aus. Ein schnellerer Hauptschutz vergrößert den Abstand zur Reserve.",
        11.4,
        g.INK,
    )
    p.draw(185, g.timeline, d)
    p.sub(410, "Wie knapp wird die Staffelung?")
    p.paragraph(
        435,
        502,
        f"Bei 5 MVA verbleiben nach dem Öffnen von Q322 noch {d.gap('B')} ms bis zum möglichen Befehl von Q265. Mit kürzerer Relaiszeit sind es {d.gap('C')} ms. In beiden Fällen bestimmt ein Fehler gegen Erde direkt hinter Q322 den kleinsten Abstand im Basisnetz.",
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
        586,
        "² In den maßgebenden Varianten ist das Stromvielfache beider Relais auf M = 20 begrenzt.",
        8.3,
        g.MUTED,
    )
    p.sub(609, "Wann begrenzt der Betrieb die Einspeisung?")
    p.paragraph(
        630,
        694,
        f"Im Hauptlauf bis 7,5 MVA sind alle Kriterien erfüllt. Im Zusatzraster bis 16 MVA bleibt die Fehlerstaffelung erhalten. Bei Lastfaktor 0,1 überschreitet die Spannung bei 1,02 pu erstmals bei {de(d.crossing(1.02, 'mv_max').pv_mva, 2)} MVA die Grenze. Bei 1,00 pu verliert Q265 zuerst die 25 % Lastreserve bei {de(d.crossing(1, 'load_265').pv_mva, 2)} MVA.",
    )
    p.paragraph(
        697,
        753,
        f"Bei 1,00 / 1,02 pu regt Q265 erstmals bei {de(d.starts(1).iloc[0].pv_mva, 2)} / {de(d.starts(1.02).iloc[0].pv_mva, 2)} MVA ohne Fehler an. Bei anhaltender Rückspeisung ist eine Abschaltung möglich. Modellannahmen und Raster erlauben keine Anschlussfreigabe.",
        9.6,
    )
    p.source(
        "schutzfaelle.csv   ·   grenzleistung.csv   ·   zusatz_grenzen.csv   ·   Fachbericht, S. 3–6"
    )


def scope(p, d):
    p.paragraph(
        108,
        166,
        "Ein PV-Park speist zwischen zwei Schutzstellen ein. Erkennt der vorgelagerte Schalter einen entfernten Fehler noch rechtzeitig? Bleibt dem nachgelagerten Schalter genügend Zeit, nur den betroffenen Abschnitt zu trennen?",
        10.7,
    )
    p.draw(181, g.network, d)
    p.sub(403, "Das Modell und die Grenzen der Schutzzonen")
    p.paragraph(
        427,
        512,
        "Aus dem Referenznetz MV Oberrhein bleiben zwei radiale Abgänge mit 68 Leitungen und zwei Ortsnetztransformatoren erhalten. Die übrigen Lasten liegen auf der Mittelspannungsseite. Ein Ersatzpark an Knoten 34 ersetzt die ursprüngliche Erzeugung. Q322 ist ein zusätzlicher Leistungsschalter am Anfang der Leitung 60.",
    )
    p.paragraph(
        516,
        588,
        "Für 68 Fehlerorte wird geprüft, ob der zuständige Schalter rechtzeitig öffnet und ein fremder Schalter auslöst. Nur an den 19 Orten hinter Q322 ist mit Q265 eine zweite Schutzstufe modelliert. Am Einspeiseknoten 39 und an den beiden 0,4-kV-Knoten fehlt eine lokale Schutzbewertung.",
    )
    p.sub(610, "Ergebnis für das untersuchte Netz")
    p.paragraph(
        636,
        747,
        f"In beiden Rastern bleibt der Abstand über {de(d.limit)} ms. Maßgeblich ist der Erdschluss an Knoten 32. Das Minimum steigt mit schnellerem Q322 von {de(d.worst.existing)} ms auf {de(d.worst.adapted)} ms. Bei hoher Rückspeisung kann Q265 jedoch auch ohne Fehler anregen. Die Betriebsgrenzen hängen vom Spannungssollwert ab.",
        10.6,
    )
    p.source(
        "pandapower 3.3.0, MV Oberrhein   ·   data/QUELLEN.md   ·   config/study.toml   ·   grenzleistung.csv"
    )


def currents(p, d):
    p.paragraph(
        109,
        165,
        "Für jeden der 71 Knoten werden metallische Kurzschlüsse einzeln berechnet. Die Tabelle zeigt Extremwerte des Anfangskurzschlusswechselstroms Ik″ bei 5 MVA und nominalen Netzparametern. Im Minimalfall lässt pandapower den Umrichterbeitrag weg.",
    )
    rows = []
    for voltage in [20, 0.4]:
        for fault, title in [("3ph", "dreipolig"), ("1ph", "gegen Erde")]:
            group = d.extreme.query(
                "pv_mva==@d.pv and vn_kv==@voltage and fault==@fault and mode==extreme"
            ).set_index("mode")
            values = [de(voltage, 0 if voltage == 20 else 1) + " kV  ·  " + title]
            for mode in ["min", "max"]:
                values.extend(
                    [de(group.at[mode, "ikss_ka"], 3), de(group.at[mode, "bus"])]
                )
            rows.append(values)
    p.table(
        175,
        [155, 105, 73, 104, 73],
        ["Ebene und Fehler", "Min. in kA", "Knoten", "Max. in kA", "Knoten"],
        rows,
    )
    p.paragraph(
        315,
        370,
        f"Erdschluss an Knoten 190 bei 5 MVA im Maximalfall (IEC 60909-0:2016). pandapower 3.3.0 addiert den Betrag des PV-Beitrags im Mitsystem und ergibt {de(d.earth.ikss_ka, 3)} kA. Das Schutzmodell berücksichtigt Phasenlage und Erdrückweg und ergibt anfangs {de(d.earth.initial_fault_ka, 3)} kA.",
    )
    p.draw(390, g.split, d)
    p.sub(616, "Mehr Strom am Fehlerort, weniger am Relais")
    v = d.split
    p.paragraph(
        642,
        749,
        f"Bei 5 MVA steigt im Zeigermodell der Strom am Fehler von {de(v.at[0, 'initial_fault_ka'], 3)} auf {de(v.at[d.pv, 'initial_fault_ka'], 3)} kA. Der Park übernimmt einen Teil der Einspeisung. An Q265 sinkt der Strom auf {de(v.at[d.pv, 'initial_265_imax_ka'], 3)} kA. Deshalb entscheidet der lokale Strom über das Ansprechen. Eine Abnahme allein belegt noch keine Schutzblindheit.",
        10.6,
    )
    p.source(
        "extremwerte.csv   ·   kurzschluss.csv   ·   METHODIK.md   ·   DIN EN 60909-0:2016-12"
    )


def grading(p, d):
    p.paragraph(
        108,
        172,
        "A steht für den Betrieb ohne PV. B ergänzt den 5-MVA-Park bei gleichen Einstellungen. C ändert bei gleicher Parkleistung nur den Zeitmultiplikator (TMS) von Q322. Die Ansprechwerte sind Primärströme. 3I₀ ist der Betrag des Summenstroms.",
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
        "Oberhalb des Ansprechwerts gilt t = 0,14 · TMS / (M^0,02 − 1) in Sekunden. Das Stromvielfache M ist auf 20 begrenzt. Jeder Kanal integriert den Zeitanteil bis zur Auslösung, zunächst 50 ms mit dem Anfangsstrom, danach mit dem Dauerstrom. Der erste Befehl zählt.",
    )
    p.draw(407, g.timeline, d)
    p.sub(634, "Was der Zeitabstand misst")
    p.paragraph(
        658,
        751,
        f"In Variante B öffnet Q322 nach {de(1000 * d.gaps.at['B', 'clear_s'], 1)} ms einschließlich 80 ms Schalterzeit. Bei fortbestehendem Fehler gäbe Q265 nach {de(1000 * d.gaps.at['B', 'trip_265_s'], 1)} ms den Befehl. Die Differenz von rund {d.gap('B')} ms liegt über der Studiengrenze von {de(d.limit)} ms. Bei Fehlern im zweiten Abgang wird auch eine Fehlauslösung durch Rückspeisung über Q265 geprüft.",
    )
    p.source(
        "schutzfaelle.csv   ·   config/study.toml   ·   ABB REF601, Abschn. 4.7   ·   IEC 60255-151"
    )


def sensitivity(p, d):
    p.paragraph(
        109,
        171,
        f"Von 0 bis 7,5 MVA tritt im 0,05-MVA-Raster kein Schutzversagen auf. Im Basisnetz (durchgezogen) sinkt der Abstand bei bisheriger Einstellung von {d.gap('B')} ms bei 5 MVA auf {de(d.end_gap)} ms bei 7,5 MVA. Gestrichelt ist das Minimum über alle Netzvarianten dargestellt.",
    )
    p.draw(180, g.sweep, d)
    p.paragraph(
        396,
        463,
        f"In den maßgebenden Varianten erreichen beide Relais M = 20. Die Minima liegen bei {de(d.worst.existing, 3)} und {de(d.worst.adapted, 3)} ms. Ohne Begrenzung sinkt das erste Minimum im Kontrolltest auf 248,56 ms. Die Tabelle zeigt den Erdschluss im Maximalfall bei bisheriger Einstellung.",
    )
    p.table(
        467,
        [156, 105, 125, 124],
        ["Netz min / max, MVA", "Fehlerort", "Basis-Z₀, ms", "Alle Z₀, ms"],
        [[pair, "32", gap, all_z] for pair, gap, all_z in d.strength_rows()],
        21,
    )
    p.sub(571, "Einfluss des Erdrückwegs bei 120 / 180 MVA")
    p.paragraph(
        594,
        646,
        f"Erdschluss an Knoten 190 im Minimalfall ohne PV-Beitrag (pandapower). Mit 5 MVA PV ergibt das Zeigermodell anfangs {de(d.z.initial_fault_ka.min(), 3)} bis {de(d.z.initial_fault_ka.max(), 3)} kA. Die Zeitabstände gelten für den Erdschluss an Knoten 32 im Maximalfall mit 5 MVA PV und bisheriger Einstellung.",
        9.3,
    )
    p.table(
        642,
        [146, 88, 94, 88, 94],
        ["Z₀ variiert", "−30 %, kA", "Abstand, ms", "+30 %, kA", "Abstand, ms"],
        list(d.zero_rows()),
        20,
    )
    p.text(
        X,
        749,
        f"Nur Trafo-Z₀ variiert (−30 / +30 %). An Knoten 14 erreicht Ik″ bei Erdschluss {de(d.lv_z.at[0.7], 3)} / {de(d.lv_z.at[1.3], 3)} kA (max., 5 MVA).",
        8.6,
    )
    p.source(
        "grenzleistung.csv   ·   schutzscan.csv   ·   kurzschluss.csv   /   Staffelung Q322 vor Q265"
    )


def operating_limits(p, d):
    p.paragraph(
        108,
        171,
        "Nach der Prüfung der Hauptstudie wurde das Raster gezielt bis 16 MVA erweitert. Die Kriterien blieben gleich. Mit 0,25 MVA Schrittweite, zwei Spannungen an Knoten 39 und zwei Lastfaktoren ergeben sich 260 Lastflüsse. Der Park speist mit cos φ = 1 ohne Blindleistungsregelung ein.",
    )
    p.draw(178, g.boundaries, d)
    p.sub(398, "Welches Kriterium greift zuerst?")
    p.paragraph(
        421,
        482,
        "Bei 1,02 pu überschreitet Knoten 34 zuerst die Spannungsgrenze. Bei 1,00 pu verliert Q265 zuerst die Lastreserve. Die Tabelle zeigt für jedes Kriterium bei Lastfaktor 0,1 den letzten zulässigen und den ersten darüberliegenden Prüfpunkt. Die genaue Schwelle dazwischen bleibt offen.",
    )
    p.table(
        485,
        [210, 150, 150],
        ["Kriterium", "1,00 pu · MVA", "1,02 pu · MVA"],
        [
            [title, *(d.interval(u, key) for u in d.voltages)]
            for key, title in [
                ("mv_max", "Knoten 34 · 1,05 pu"),
                ("load_265", "Q265 · 25 % Lastreserve"),
                ("line", "Leitung 59 · 100 %"),
                ("pickup_265", "Q265 · Phasenanregung"),
            ]
        ],
        23,
    )
    p.sub(619, "Bei Lastfaktor 0,6 zählt der Ausgangszustand")
    p.paragraph(
        644,
        750,
        f"Q265 regt bei keiner der beiden Spannungen an. Bei 1,02 pu sind alle Betriebskriterien erfüllt. Bei 1,00 pu fließen durch Q270 bereits ohne PV {de(d.initial_current, 2)} A. An allen 65 Punkten liegt der Strom über der Reservegrenze von 240 A und unter dem Ansprechwert von 300 A. Der Ansprechwert wurde bei 1,02 pu ohne PV festgelegt und für 1,00 pu beibehalten.",
    )
    p.source("zusatz_betrieb.csv   ·   zusatz_grenzen.csv   ·   config/study.toml")


def pickup(p, d):
    p.paragraph(
        108,
        170,
        f"Bei 1,25 · I > 350 A fehlt die geforderte Lastreserve. Das ungerichtete Phasenrelais regt erst bei I > 350 A an. An allen {int(d.operating.pickup_265.sum())} solchen Punkten fließt Wirkleistung zum Netz zurück. Leitung 59 ist dann bereits überlastet.",
    )
    p.draw(175, g.export_current, d)
    p.sub(392, "Mögliche Abschaltung ohne Kurzschluss")
    p.paragraph(
        416,
        471,
        "Die Modellzeiten setzen konstanten Strom und einen leeren Zeitgeber voraus. Zur Befehlszeit kommen 80 ms Schalterzeit hinzu. Nahe 350 A können kleine Mess- und Gerätetoleranzen die Zeiten stark verändern oder die Anregung verhindern.",
    )
    rows = []
    for u in d.voltages:
        for r in d.starts(u).iloc[[0, -1]].itertuples():
            rows.append(
                [
                    de(u, 2),
                    de(r.pv_mva, 2),
                    de(r.i_265_a, 3),
                    de(r.trip_265_s, 3),
                    de(r.clear_265_s, 3),
                ]
            )
    p.table(
        476,
        [102, 90, 90, 118, 110],
        ["U39 in pu", "PV · MVA", "Q265 · A", "Befehl · s", "Öffnung · s"],
        rows,
        22,
    )
    p.sub(601, "Dreipoliger Kurzschluss in Abgang B")
    p.paragraph(
        622,
        680,
        "Der PV-Strom fließt über Q265 zurück zu Knoten 39. In den ersten 50 ms überschreitet er 350 A erstmals bei 11,25 MVA, ab 12,25 MVA bleibt er auch danach über der Schwelle. Bei 16 MVA öffnet Q270 spätestens nach 0,592 s. Q265 würde bei fortbestehendem Fehler erst nach 5,519 s den Befehl geben.",
        9.6,
    )
    p.sub(681, "Staffelung in Abgang A")
    p.paragraph(
        701,
        755,
        f"Der Suchlauf umfasst 65 Leistungen und {de(len(d.extra))} Fälle mit je 68 Fehlerorten. An 19 Orten hinter Q322 bleiben mindestens {de(d.worst.existing)} ms, nach Anpassung {de(d.worst.adapted)} ms. Alle Zeitgeber starten bei null. Eine vorherige Anregung kann die Reserve verkürzen.",
        9.6,
    )
    p.source(
        "zusatz_betrieb.csv   ·   zusatz_schutzscan.csv   ·   tests/test_sensitivity.py   ·   METHODIK.md"
    )


def duty(p, d):
    p.paragraph(
        107,
        177,
        "Der Vergleich umfasst die modellierten Knoten im Hauptraster von 0 bis 7,5 MVA. Fehler direkt an den Schalterklemmen fehlen. Es zählt der größere symmetrische Strom aus Anfangs- und Dauerzustand. Der Strom bei Kontakttrennung wurde nicht berechnet.",
    )
    p.draw(186, g.equipment, d)
    rows = []
    for item, metric, name, unit in [
        ("cb_270", "ac", "Q270 · Wechselstrom", "kA"),
        ("cb_270", "peak", "Q270 · Stoßstrom", "kA"),
        ("bus_39", "peak", "Schiene 39 · Stoßstrom", "kA"),
        ("bus_39", "energy", "Schiene 39 · I²t", "kA²s"),
        ("cable_60", "energy", "L60 · Leiter-I²t", "kA²s"),
    ]:
        r = d.duty_max(item, metric)
        rows.append([name, de(r.bus), de(r.maximum, 3), de(r.limit, 3), unit])
    p.table(
        393,
        [181, 70, 94, 98, 67],
        ["Dreipoliger Fehler", "Knoten", "Maximum", "Vergleich", "Einheit"],
        rows,
        23,
    )
    p.sub(555, "Reichweite des Vergleichs")
    p.paragraph(
        580,
        658,
        "Die geprüften Werte bleiben unter den Kataloggrenzen. Die 0,50 s für Schiene 39 sind eine Annahme. Der Einspeiseschutz fehlt im Modell, daher liefert die Staffelung dort keine Abschaltzeit. Für L60 zählt nur die netzseitige Hauptabschaltung. Kabelschirm und Leiter-I²t bei Reserveabschaltung bleiben offen.",
    )
    r = d.duty_max("cb_270", "ac", "1ph")
    p.paragraph(
        661,
        749,
        f"Bei einpoligen Fehlern wird nur der symmetrische Schalterstrom verglichen. An Q270 erreicht er {de(r.maximum, 3)} kA. Für diese Fehler fehlen Stoßstrom und thermischer Nachweis. Für eine Schalterauswahl sind außerdem Gleichanteil und wiederkehrende Spannung zu prüfen.",
    )
    p.source(
        "betriebsmittel.csv   ·   data/QUELLEN.md   /   ABB VD4 und UniGear ZS1   ·   BAYKA NA2XS2Y"
    )


def verification(p, d):
    p.sub(114, "Unabhängige Rechnung am Knoten 190")
    p.paragraph(
        139,
        215,
        "Ohne PV führt ein einziger Pfad von Knoten 39 zum entfernten Fehlerort. Die Handrechnung addiert die komplexe Quellimpedanz und drei nach Leitungstyp gruppierte Impedanzen. Für einen dreipoligen Fehler gilt Ik″ = c · Un / (√3 · |Z|) mit Un = 20 kV und Spannungsfaktor c.",
    )
    p.table(
        214,
        [109, 59, 94, 115, 133],
        ["Grenzfall", "c", "|Z| in Ω", "Hand, kA", "pandapower, kA"],
        [
            [name, de(r.c, 2), de(r.z_ohm, 6), de(r.hand_ka, 6), de(r.pandapower_ka, 6)]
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
        "Beide relativen Abweichungen liegen unter 0,000001 % bei einer Prüfgrenze von 1 %. Eine weitere Rechnung in symmetrischen Komponenten prüft die Anfangsströme und die Strombilanz. Die Verfahren teilen sich die Eingaben. Fehler in der angenommenen Erdung bleiben deshalb möglich.",
    )
    p.sub(390, "Hauptstudie · 0 bis 7,5 MVA bei 1,02 pu")
    p.paragraph(
        416,
        484,
        f"Bei den Lastfaktoren 0,1 und 0,6 liegen die Mittelspannungen in {de(len(d.loads))} Lastflüssen zwischen {de(d.loads.mv_min_pu.min(), 3)} und {de(d.loads.mv_max_pu.max(), 3)} pu. Die maximale Leitungsauslastung beträgt {de(d.loads.line_max_percent.max(), 1)} %, die der Transformatoren {de(d.loads.trafo_max_percent.max(), 1)} %. Kein Betriebspunkt scheitert an den gesetzten Grenzen.",
    )
    p.paragraph(
        489,
        548,
        f"Die längste netzseitige Abschaltzeit des Hauptschutzes beträgt {de(d.scan.max_clear_s.max(), 3)} s bei erlaubten 1,50 s. Der späteste Reservebefehl erfolgt nach {de(d.scan.max_backup_command_s.max(), 3)} s. Auch mit 80 ms Schalterzeit bleibt die Reserve innerhalb von 2,00 s.",
    )
    p.sub(569, "Vor einer Übertragung auf ein reales Netz")
    p.paragraph(
        595,
        668,
        "Netzbetreiber und Anlagenhersteller müssten Erdungsart, Nullimpedanzen, Wandlerdaten, Kennlinien und die Wechselrichterregelung bestätigen. Öffnet der Abgangsschalter vor dem Park, kann dieser den Fehler weiter speisen. Der Entkupplungsschutz ist separat zu untersuchen.",
    )
    p.paragraph(
        680,
        750,
        "Zweipolige Fehler, die Koordination mit Niederspannungssicherungen, dynamische Vorgänge, Lichtbögen, Distanz- und Differentialschutz bleiben offen. Die vollständigen Normtexte wurden nicht geprüft. Die Ergebnisse sind kein Konformitätsnachweis.",
        9.6,
        g.MUTED,
    )
    p.source(
        "handrechnung.csv   ·   data/pfad_190.csv   ·   betrieb.csv   ·   schutzscan.csv   ·   METHODIK.md"
    )


def render(d):
    directory = OUT / "reports"
    directory.mkdir(exist_ok=True, parents=True)
    sections = [
        ("Netz und Ergebnis", TITLE, scope),
        ("Kurzschluss", "Fehlerstrom und Zweigstrom", currents),
        ("Schutz", "Zeitstaffelung im Basisnetz", grading),
        ("Sensitivität", "Parkleistung und Nullimpedanz", sensitivity),
        (
            "Zusatzstudie · Betrieb",
            "Betriebsgrenzen bei Rückspeisung",
            operating_limits,
        ),
        ("Zusatzstudie · Schutz", "Q265 bei Rückspeisung und Kurzschluss", pickup),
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

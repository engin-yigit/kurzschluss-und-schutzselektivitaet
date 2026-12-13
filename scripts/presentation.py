"""Build the German GitHub overview, figures and vector reports from CSV."""

import figures
import reports
from study_data import AUTHOR, DATE, LONG, ROOT, SHORT, Study, de


def overview(d):
    v = d.split
    breaker = d.duty_max("cb_270", "ac")
    cable = d.duty_max("cable_60", "energy")
    boundaries = "\n".join(
        f"| {title} | {d.interval(1, key)} | {d.interval(1.02, key)} |"
        for title, key in [
            ("Knoten 34 über 1,05 pu", "mv_max"),
            ("Q265 über 280 A · 25 % Reserve unterschritten", "load_265"),
            ("Leitung 59 über 100 %", "line"),
            ("Q265 über 350 A · Phasenanregung", "pickup_265"),
        ]
    )
    first, second = [d.starts(u).iloc[0] for u in d.voltages]
    grid_rows = "\n".join(
        f"| {pair} | {base} | {worst} |" for pair, base, worst in d.strength_rows()
    )
    return f"""# Kurzschluss und Schutzselektivität

Modellstudie mit pandapower im 20-kV-Netz MV Oberrhein · {AUTHOR} · {DATE}

## Auf einen Blick

**Bleibt der Überstromschutz mit einem 5-MVA-PV-Park selektiv?** Im Modell ja. Die bisherige Einstellung reicht aus. Im Basisnetz bleiben nach dem Öffnen von Q322 noch **{d.gap("B")} ms** bis zum möglichen Reservebefehl von Q265. Für diese Modellstudie wurde ein Mindestabstand von {de(d.limit)} ms angesetzt.

![Zeitabstand bei einem Erdschluss an Knoten 32, ohne Park {d.gap("A")} ms, mit Park {d.gap("B")} ms und nach Anpassung {d.gap("C")} ms](results/figures/staffelung.png)

Im Hauptlauf bis {de(d.top, 1)} MVA bleiben auch alle Betriebsgrenzen gewahrt. **Bei höherer Rückspeisung kann Q265 ohne Kurzschluss ansprechen.** Im Zusatzlauf bis 16 MVA wird bei geringer Last schon vorher eine Betriebsgrenze erreicht. Welche zuerst greift, hängt von der Spannung an Knoten 39 ab.

Die Staffelung umfasst 19 Fehlerorte hinter Q322. Erdung, Relaiswerte und Schalterzeiten sind Annahmen. Die Rechnung ist keine Anschluss- oder Einstellfreigabe.

[Einseitige Kurzfassung](results/reports/{SHORT}) · [Fachbericht mit Rechenkontrolle](results/reports/{LONG}) · [Methodik](METHODIK.md)

<details>
<summary>English summary</summary>

This 20 kV model study tests whether a PV plant compromises overcurrent protection. At 5 MVA, the base case leaves {d.gap("B")} ms between primary clearing and the prospective backup command. Across the sampled grid and PV scenarios, the minimum is {de(d.worst.existing)} ms against a study criterion of {de(d.limit)} ms. Fault grading holds at all sampled ratings up to 16 MVA with initially idle timers. Under light load, sustained reverse power flow can trigger Q265 without a fault. The first sampled pickup occurs at {first.pv_mva:.2f} or {second.pv_mva:.2f} MVA depending on the voltage setpoint, after line 59 exceeds its rating. Actual earthing, relay characteristics and plant disconnection require separate verification.

</details>

## Fragestellung und Vorgehen

Ein PV-Park zwischen zwei Schutzstellen kann den Strom an der Fehlerstelle erhöhen und zugleich den Strom am vorgelagerten Relais senken. Deshalb werden Fehlerstrom, lokale Schalterströme und Abschaltfolge getrennt berechnet.

![Zwei radiale Abgänge ab Knoten 39 mit PV an Knoten 34 zwischen Q265 und Q322](results/figures/netz.png)

1. **Kurzschluss.** Bei 0 / 2,5 / 5 / 7,5 MVA und für 71 Knoten werden dreipolige Fehler und einpolige Fehler gegen Erde im Minimal- und Maximalfall berechnet. Die [Extremwerte](results/tables/extremwerte.csv) beziehen sich auf das Basisnetz mit 120 / 180 MVA und nominalen Nullimpedanzen.
2. **Schutz.** Ein separates Zeigermodell berücksichtigt die PV auch bei schwacher Einspeisung. Es liefert die Ströme für die inversen Überstromrelais. An 68 Mittelspannungsknoten werden Auslösung, Abschaltzeit und Fremdauslösung geprüft. Hinter Q322 kommt die Staffelung mit Q265 hinzu.
3. **Sensitivität.** Für beide Einstellsätze wird die Parkleistung im Hauptlauf von 0 bis 7,5 MVA in Schritten von 0,05 MVA variiert. Drei Netzstärken und neun Varianten der Nullimpedanz Z₀ bilden die Unsicherheit des Erdrückwegs ab. Ein separater Zusatzlauf untersucht die Betriebsgrenzen und die Fehlerstaffelung bis 16 MVA.

## Ergebnisse

### Was ändert der Park?

Beim dreipoligen Fehler an Knoten 190 steigt im Zeigermodell der Anfangsstrom im Maximalfall von {de(v.at[0, "initial_fault_ka"], 3)} auf {de(v.at[d.pv, "initial_fault_ka"], 3)} kA. An Q265 sinkt er auf {de(v.at[d.pv, "initial_265_imax_ka"], 3)} kA. Das Relais spricht weiterhin an. [Stromteilung](results/figures/stromteilung.png) · [Einzelwerte](results/data/kurzschluss.csv)

Den engsten Zeitabstand bestimmt in allen drei Varianten ein einpoliger Fehler an Knoten 32 im Maximalfall. Die 80 ms Schalterzeit sind bereits abgezogen.

| [Variante im Basisnetz](results/tables/schutzfaelle.csv) | PV in MVA | Zeitmultiplikator Q322 | Abstand in ms |
|---|---:|---:|---:|
| A · ohne Park | 0 | 0,07 | {d.gap("A")} |
| B · bisherige Einstellung | 5 | 0,07 | {d.gap("B")} |
| C · schnellere Hauptstufe | 5 | 0,05 | {d.gap("C")} |

### Wie viel Zeitreserve bleibt bis 7,5 MVA?

Im [Suchlauf](results/data/schutzscan.csv) tritt an keinem der {len(d.powers)} Leistungspunkte Schutzblindheit, eine Fehlauslösung oder eine Zeitverletzung auf. Auch die {len(d.loads)} [Lastflüsse](results/data/betrieb.csv) bleiben innerhalb der Betriebsgrenzen. {de(d.top, 1)} MVA ist der letzte Prüfpunkt. Eine Grenze zwischen den Stützstellen oder darüber hinaus bleibt offen.

![Kleinster Zeitabstand je Parkleistung im Basisnetz und über alle Varianten](results/figures/pv_scan.png)

Im Basisnetz sinkt der Abstand bei bisheriger Einstellung von **{d.gap("B")} ms bei 5 MVA** auf **{de(d.end_gap)} ms bei 7,5 MVA**. Die Tabelle zeigt das Minimum je Netzstärke über das gesamte Hauptraster. Maßgeblich bleibt der Erdschluss an Knoten 32 mit Q322 als Hauptschutz und Q265 als Reserve.

| Netz min / max in MVA | Nominales Z₀, ms | Alle Z₀-Varianten, ms |
|---|---:|---:|
{grid_rows}

Die gestrichelten Linien verlaufen waagerecht, weil beide Relais in den für das Minimum maßgebenden Varianten die Kennliniengrenze erreichen. Bei M = 20 folgen die Minima von {de(d.worst.existing, 3)} und {de(d.worst.adapted, 3)} ms direkt aus den Zeitmultiplikatoren und der Schalterzeit. Ohne Begrenzung sinkt das erste Minimum im [Kontrolltest](tests/test_protection.py) auf 248,56 ms.

Bei nominaler Netzstärke ergeben sich für einen Erdschluss an Knoten 190 im Minimalfall je nach Z₀ folgende Bereiche.

| Rechenweg | Strom in kA |
|---|---:|
| pandapower · ohne Umrichterbeitrag | {de(d.z.ikss_ka.min(), 3)} bis {de(d.z.ikss_ka.max(), 3)} |
| Zeigermodell · 5 MVA PV, Anfangsstrom | {de(d.z.initial_fault_ka.min(), 3)} bis {de(d.z.initial_fault_ka.max(), 3)} |
| Zeigermodell · 5 MVA PV, Dauerstrom | {de(d.z.sustained_fault_ka.min(), 3)} bis {de(d.z.sustained_fault_ka.max(), 3)} |

Auch im Maximalfall unterscheiden sich die Verfahren. Bei nominalem Z₀, Basisnetz und 5 MVA ergibt der Erdschluss an Knoten 190 in pandapower {de(d.earth.ikss_ka, 3)} kA. Das Zeigermodell ergibt anfangs {de(d.earth.initial_fault_ka, 3)} kA, weil es die Phasenlage und den Erdrückweg für den PV-Beitrag berücksichtigt.

Die Dreieckwicklung entkoppelt das Nullsystem der Transformatoren auf der Mittelspannungsseite. An Knoten 14 (0,4 kV) ändert sich der einpolige Maximalstrom in pandapower bei 5 MVA dagegen von {de(d.lv_z.at[0.7], 3)} auf {de(d.lv_z.at[1.3], 3)} kA, wenn nur das Transformator-Z₀ von 70 % auf 130 % steigt.

[Alle Netzvarianten](results/tables/grenzleistung.csv) · [Beobachtete Wechsel](results/tables/wechsel.csv) (nur Kopfzeile, da kein Wechsel auftrat)

### Welche Grenze wird bei höherer Rückspeisung zuerst erreicht?

Nach der technischen Prüfung wurde ein separates Raster von 0 bis 16 MVA mit 0,25 MVA Schrittweite ergänzt. Die Kriterien blieben gleich. Die {len(d.operating)} [Lastflüsse](results/data/zusatz_betrieb.csv) kombinieren zwei Spannungen an Knoten 39 mit zwei Lastfaktoren. Der Park speist mit cos φ = 1 ohne Blindleistungsregelung ein.

![Erste Überschreitung je Kriterium bei Lastfaktor 0,1 und zwei Spannungssollwerten](results/figures/betriebsgrenzen.png)

Bei geringer Last (Faktor 0,1) entscheidet der Spannungssollwert über die Reihenfolge. Mit 1,02 pu wird zuerst die Spannungsgrenze überschritten. Mit 1,00 pu fällt zuerst die Lastreserve von Q265 unter 25 %. Die [Intervallgrenzen](results/tables/zusatz_grenzen.csv) geben pro Kriterium den letzten bestandenen und den ersten überschrittenen Prüfpunkt in MVA an.

| Kriterium | 1,00 pu | 1,02 pu |
|---|---:|---:|
{boundaries}

**Die Lastreserve ist bereits bei 1,25 · I > 350 A unterschritten.** Das ungerichtete Phasenrelais an Q265 regt erst bei I > 350 A an. An allen {int(d.operating.pickup_265.sum())} solchen Punkten fließt Wirkleistung zum Netz zurück und Leitung 59 ist bereits überlastet. Bei konstantem Strom und leerem Zeitgeber könnte Q265 ohne Fehler öffnen. Am ersten Anregepunkt beträgt die rechnerische Abschaltzeit bei 1,00 pu {de(first.clear_265_s, 3)} s und bei 1,02 pu {de(second.clear_265_s, 3)} s, jeweils einschließlich 80 ms Schalterzeit. Knapp über 350 A reagiert die berechnete Zeit stark auf kleine Stromänderungen. Gerätetoleranzen können bereits die Anregung beeinflussen. [Stromverlauf an Q265](results/figures/q265.png)

Bei Lastfaktor 0,6 regt Q265 an keinem Prüfpunkt an. Bei 1,02 pu werden alle Betriebskriterien eingehalten. Bei 1,00 pu fließen durch Q270 bereits ohne PV {de(d.initial_current, 2)} A. Der Strom liegt an allen 65 Punkten über der Reservegrenze von 240 A und unter dem Ansprechwert von 300 A. Der Ansprechwert wurde für den Betrieb ohne PV bei 1,02 pu abgeleitet und für 1,00 pu beibehalten.

**Im Fehlerfall** bleibt die Staffelung bei allen 65 Leistungswerten gewahrt. Der [zusätzliche Schutzlauf](results/data/zusatz_schutzscan.csv) prüft {de(len(d.extra))} Fälle mit je 68 Fehlerorten unabhängig von Last und Spannungssollwert, auch außerhalb der Betriebsgrenzen. Die Zeitgeber starten bei null. Die Minima liegen bei {de(d.worst.existing)} und {de(d.worst.adapted)} ms. Die [Wechseltabelle](results/tables/zusatz_wechsel.csv) enthält nur die Kopfzeile. Die Stichproben bestimmen keine zulässige Anschlussleistung.

### Löst Q265 bei einem Fehler im Nachbarabgang aus?

Bei einem **dreipoligen Kurzschluss in Abgang B** fließt der PV-Beitrag über Q265 zum Knoten 39. In den ersten 50 ms überschreitet er 350 A erstmals bei **11,25 MVA**. Erst bei **12,25 MVA** bleibt er auch danach über der Schwelle. Diese Prüfpunkte gelten für den Fehlerfall.

Bei 16 MVA öffnet Q270 im Modell spätestens nach **0,592 s**. Q265 würde bei fortbestehendem Fehler und anfangs leerem Zeitgeber erst nach **5,519 s** den Befehl geben. Im [Vergleich aller 32 Fehlerorte in Abgang B](tests/test_sensitivity.py) tritt kein Fremdbefehl bis zur Abschaltung auf. Ein schon vor dem Fehler laufender Zeitgeber könnte die verbleibende Zeit verkürzen.

### Wie stark werden die Betriebsmittel beansprucht?

Bei dreipoligen Fehlern an den modellierten Knoten (Hauptraster von 0 bis 7,5 MVA) erreicht der höchste symmetrische Schalterstrom {de(breaker.maximum, 3)} kA an Q270 bei einem Vergleichswert von {de(breaker.limit)} kA. Das Leiter-I²t der Leitung 60 liegt bei höchstens {de(cable.maximum, 3)} von {de(cable.limit, 3)} kA²s. Für den Schaltervergleich zählt der größere Wert aus Anfangs- und Dauerstrom. Der Strom bei Kontakttrennung und Fehler direkt an den Schalterklemmen wurden nicht untersucht. Für Schiene 39 wird eine Abschaltzeit von 0,50 s angenommen, da der Einspeiseschutz fehlt. [Grafik](results/figures/beanspruchung.png) · [Vergleich nach Betriebsmittel und Kriterium](results/tables/betriebsmittel.csv)

## Validierung

- Die [Handrechnung](results/tables/handrechnung.csv) für Knoten 190 ohne PV ergibt dreipolig {de(d.hand.at["min", "hand_ka"], 6)} kA im Minimum und {de(d.hand.at["max", "hand_ka"], 6)} kA im Maximum. Beide relativen Abweichungen zu pandapower liegen unter 0,000001 % bei einer Prüfgrenze von 1 %.
- Eine [separate Komponentenrechnung](src/kurzschluss/sequences.py) prüft die Kurzschlussströme und die Strombilanz. Die [Tests](tests/) prüfen unter anderem Ansprechgrenzen, Stromrichtung und Auslösezeiten. Beide Rechenwege beruhen auf denselben Eingangsdaten.

## Grenzen und offene Punkte

- Die niederohmige Erdung ist angenommen. Für eine reale Bewertung fehlen gemessene Nullimpedanzen, Wandlerdaten und geprüfte Geräteeinstellungen.
- Die netzseitige Abschaltung bestätigt keine Trennung des Parks. Eingangsschutz an Knoten 39 und lokaler Niederspannungsschutz fehlen.
- Einpolig wird nur der symmetrische Schalterstrom verglichen. Stoßstrom und thermische Beanspruchung bleiben für diese Fehler offen. Zweipolige Fehler, Kabelschirm, Leiter-I²t bei Reserveabschaltung und Koordination mit Niederspannungssicherungen sind ausgenommen.
- Die Studie orientiert sich an IEC 60909-0:2016 und IEC 60255-151. Sie liefert keinen Normkonformitätsnachweis und keine vollständige Schutzkoordination.

## Reproduktion

Vorausgesetzt werden Linux, CPython 3.13.9 und die Poppler-Werkzeuge `pdfinfo` und `pdftotext` im Suchpfad. Im Projektverzeichnis ausführen.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/reproduce.py
python -m pytest -q
```

Der Gesamtlauf erzeugt Tabellen, Grafiken, PDF-Berichte und diese Datei neu und prüft die Ausgabe. Für die Schnellprüfung vorhandener Ergebnisse genügt in derselben Umgebung `python scripts/verify_delivery.py`. Das Referenznetz ist im festgelegten pandapower-Paket enthalten.

## Projektstruktur

| Verzeichnis | Inhalt |
|---|---|
| [config](config/) und [data](data/) | Parameter, Pfadgruppen und Quellen |
| [src/kurzschluss](src/kurzschluss/) | Netzaufbau, Fehlerströme, Schutz und Betriebsmittel |
| [scripts](scripts/) und [tests](tests/) | Reproduktion, Darstellung und Prüfungen |
| [results](results/) | [Daten](results/data/), [Tabellen](results/tables/), [Grafiken](results/figures/) und [Berichte](results/reports/) |

## Quellen und Lizenz

Die [Eingangsdaten](data/QUELLEN.md) trennen Referenznetz, Herstellerangaben und Studienannahmen. Für den eigenen Code gilt die [MIT-Lizenz](LICENSE). Quellen und Rechte Dritter sind in [THIRD_PARTY.md](THIRD_PARTY.md) aufgeführt.
"""


def main():
    d = Study()
    figures.style()
    figures.render(d)
    reports.render(d)
    (ROOT / "README.md").write_text(overview(d), encoding="utf-8")


if __name__ == "__main__":
    main()

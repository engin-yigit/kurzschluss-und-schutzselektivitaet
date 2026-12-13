# Kurzschluss und Schutzselektivität

*Modellstudie mit Python und pandapower im 20-kV-Netz MV Oberrhein | Engin Yiğit | Stand 13. Dezember 2026*

![Python 3.13](https://img.shields.io/badge/Python-3.13-blue) ![pandapower 3.3.0](https://img.shields.io/badge/pandapower-3.3.0-orange) ![Code unter MIT](https://img.shields.io/badge/Code-MIT-green)

## Auf einen Blick

Mit dem 5-MVA-PV-Park bleibt der Überstromschutz im Modell bei unveränderten Einstellungen **selektiv**. Q322 schützt den Abschnitt von Abgang A hinter dem Park. Q265 sitzt am Anfang des Abgangs an Knoten 39 und übernimmt für diesen Abschnitt den Reserveschutz. Q270 schützt den benachbarten Abgang B.

![Zwei radiale Abgänge ab Knoten 39 mit PV an Knoten 34 zwischen Q265 und Q322](results/figures/netz.png)

Bei 5 MVA bleiben im Basisnetz zwischen der Öffnung von Q322 und dem möglichen Reservebefehl von Q265 mindestens **280 ms**. Die Studie fordert 200 ms Mindestabstand.

![Zeitabstand bei einem Erdschluss an Knoten 32, ohne Park 289 ms, mit Park 280 ms und nach Anpassung 325 ms](results/figures/staffelung.png)

In der Hauptstudie bis 7,5 MVA bleiben alle Betriebsgrenzen gewahrt. Bei [anhaltend hoher Rückspeisung](#welche-grenze-wird-bei-höherer-rückspeisung-zuerst-erreicht) kann Q265 jedoch **ohne Fehler auslösen**. Bei geringer Last regt Q265 erstmals bei 14,25 MVA (1,00 pu) bzw. 14,50 MVA (1,02 pu) an, wenn Leitung 59 bereits überlastet ist.

[Kurzfassung (PDF)](results/reports/Kurzschluss_und_Schutzselektivitaet_Kurzfassung_DE.pdf) | [Fachbericht (PDF)](results/reports/Kurzschluss_und_Schutzselektivitaet_Bericht_DE.pdf) | [Methodik](METHODIK.md)

<details>
<summary>English summary</summary>

With a 5 MVA PV plant, the existing protection remains selective. In the base case, Q322 opens at least 280 ms before Q265 would issue a backup trip command. Across fault scenarios up to 16 MVA, minimum margins are 260 ms with existing settings and 305 ms with faster primary protection, above the 200 ms criterion. Under light load, sustained reverse power flow can trip Q265 without a fault. Pickup first occurs at 14.25 MVA (1.00 pu) or 14.50 MVA (1.02 pu), with line 59 already overloaded. Timers start at zero. Earthing, relay settings and plant disconnection require separate verification.

</details>

## Fragestellung und Vorgehen

Ein PV-Park kann den Fehlerstrom erhöhen und zugleich den Strom am vorgelagerten Relais senken. Entscheidend ist deshalb der lokale Strom.

An 71 Knoten berechnet pandapower dreipolige Kurzschlüsse und einpolige Erdschlüsse für 0 MVA, 2,5 MVA, 5 MVA und 7,5 MVA Parkleistung im Minimal- und Maximalfall. Die [Extremwerte](results/tables/extremwerte.csv) gelten für das Basisnetz mit 120 bzw. 180 MVA Kurzschlussleistung und nominalen Nullimpedanzen (Z₀).

Ein separates Zeigermodell berücksichtigt den Park auch bei schwacher Netzeinspeisung. An 68 Mittelspannungsknoten werden Auslösung, Abschaltzeit und mögliche Fehlauslösungen geprüft, an den 19 Knoten hinter Q322 zusätzlich der Zeitabstand zu Q265.

Die Hauptstudie kombiniert für beide Einstellsätze drei Netzstärken und neun Z₀-Varianten bei Parkleistungen von 0 bis 7,5 MVA in 0,05-MVA-Schritten.

## Ergebnisse

### Was ändert der Park?

Für den dreipoligen Kurzschluss an Knoten 190 liefert das Zeigermodell im Maximalfall anfangs 2,015 kA ohne Park und 2,127 kA mit 5 MVA PV. Weil der Park einen Teil des Fehlerstroms liefert, sinkt der Strom an Q265 auf 1,971 kA. Das Relais spricht weiterhin an.

[Stromteilung](results/figures/stromteilung.png) | [Einzelwerte](results/data/kurzschluss.csv)

In allen drei Varianten ist der Zeitabstand beim Erdschluss an Knoten 32 im Maximalfall am kleinsten. Die 80 ms Schalterzeit von Q322 sind bereits abgezogen.

| [Variante im Basisnetz](results/tables/schutzfaelle.csv) | PV in MVA | Zeitmultiplikator Q322 | Abstand in ms |
|---|---:|---:|---:|
| A, ohne Park | 0 | 0,07 | 289 |
| B, bisherige Einstellung | 5 | 0,07 | 280 |
| C, schnellere Hauptstufe | 5 | 0,05 | 325 |

### Wie viel Zeitreserve bleibt bis 7,5 MVA?

An keinem der 151 [Prüfpunkte](results/data/schutzscan.csv) treten Schutzblindheit, Fehlauslösungen oder Zeitverletzungen auf. Alle 302 [Lastflüsse](results/data/betrieb.csv) bei 1,02 pu halten die Betriebsgrenzen ein.

![Kleinster Zeitabstand je Parkleistung im Basisnetz und über alle Varianten](results/figures/pv_scan.png)

Im Basisnetz sinkt der Abstand bei bisheriger Einstellung von 280 ms bei 5 MVA auf 275 ms bei 7,5 MVA. Die Tabelle zeigt die Minima je Netzstärke für den Erdschluss an Knoten 32.

| Netz min / max in MVA | Nominales Z₀, ms | Alle Z₀-Varianten, ms |
|---|---:|---:|
| 96 / 144 | 294 | 260 |
| 120 / 180 | 275 | 260 |
| 144 / 216 | 262 | 260 |

Die gestrichelten Linien verlaufen waagerecht, weil beide Relais in den maßgebenden Varianten das maximale Stromvielfache M = 20 erreichen. Dadurch bestimmen allein die Zeitmultiplikatoren und die Schalterzeit die Minima von 260 ms bei bisheriger und 305 ms bei angepasster Einstellung. Ohne Begrenzung der Kennlinie sinkt das erste Minimum auf 249 ms.

Beim Erdschluss an Knoten 190 ergeben sich im Basisnetz je nach Z₀ folgende Ströme im Minimalfall.

| Rechenweg | Strom in kA |
|---|---:|
| pandapower, ohne Umrichterbeitrag | 0,569 bis 0,858 |
| Zeigermodell mit 5 MVA PV, Anfangsstrom | 0,614 bis 0,927 |
| Zeigermodell mit 5 MVA PV, Dauerstrom | 0,610 bis 0,920 |

Im Maximalfall liefert pandapower dort bei nominalem Z₀ und 5 MVA einen Anfangsstrom von 1,275 kA. Das Zeigermodell ergibt 1,227 kA, weil es auch die Phasenlage und den Erdrückweg des PV-Beitrags berücksichtigt.

Die Dreieckwicklung entkoppelt das Nullsystem der Transformatoren auf der Mittelspannungsseite. Steigt allein das Transformator-Z₀ von 70 % auf 130 %, sinkt der einpolige Maximalstrom an Knoten 14 (0,4 kV) in pandapower bei 5 MVA von 17,3 auf 14,5 kA.

[Alle Netzvarianten](results/tables/grenzleistung.csv)

### Welche Grenze wird bei höherer Rückspeisung zuerst erreicht?

Die Zusatzstudie kombiniert Parkleistungen von 0 bis 16 MVA (Schrittweite 0,25 MVA, cos φ = 1) mit 1,00 und 1,02 pu an Knoten 39 und den Lastfaktoren 0,1 und 0,6.

Bei geringer Last greift mit 1,02 pu zuerst die Spannungsgrenze, mit 1,00 pu die Lastreserve von Q265.

| [Grenze eingehalten → überschritten (MVA)](results/tables/zusatz_grenzen.csv) | 1,00 pu | 1,02 pu |
|---|---:|---:|
| Knoten 34 über 1,05 pu | 15,25 → 15,50 | 9,25 → 9,50 |
| Q265 über 280 A (25 % Lastreserve unterschritten) | 11,50 → 11,75 | 11,50 → 11,75 |
| Leitung 59 über 100 % | 13,75 → 14,00 | 14,00 → 14,25 |
| Q265 über 350 A (Phasenanregung) | 14,00 → 14,25 | 14,25 → 14,50 |

An den ersten Anregepunkten könnte Q265 bei konstantem Strom nach 228 s (1,00 pu) bzw. 214 s (1,02 pu) ohne Fehler öffnen. Die [Fehlerstaffelung](results/data/zusatz_schutzscan.csv) bleibt bis 16 MVA erhalten.

Bei Lastfaktor 0,6 und 1,00 pu überschreitet Q270 schon ohne PV mit 241,4 A die [Reservegrenze](METHODIK.md#lastfluss-und-anregung-im-betrieb) von 240 A.

### Löst Q265 bei einem Fehler im Nachbarabgang aus?

Bei einem dreipoligen Kurzschluss in Abgang B fließt der PV-Beitrag über Q265 zu Knoten 39. In den ersten 50 ms überschreitet er 350 A erstmals bei 11,25 MVA, ab 12,25 MVA auch danach.

Bis zur Abschaltung durch Q270 bleibt Q265 an allen [32 Fehlerorten](tests/test_sensitivity.py) ohne Auslösebefehl. Bei 16 MVA öffnet Q270 spätestens nach 0,592 s, während Q265 bei fortbestehendem Fehler erst nach 5,52 s den Befehl gäbe.

### Wie stark werden die Betriebsmittel beansprucht?

Bei dreipoligen Fehlern der Hauptstudie erreicht der symmetrische Schalterstrom an Q270 höchstens 6,101 kA bei einem Vergleichswert von 16 kA. Maßgeblich ist der größere Wert aus Anfangs- und Dauerstrom. Das Leiter-I²t der Leitung 60 beträgt höchstens 2,733 von 302,4 kA²s.

[Grafik](results/figures/beanspruchung.png) | [Einzelwerte je Betriebsmittel](results/tables/betriebsmittel.csv)

## Validierung

Die [Handrechnung](results/tables/handrechnung.csv) für den dreipoligen Kurzschluss an Knoten 190 ohne PV ergibt 1,315 kA im Minimum und 2,015 kA im Maximum. Die Ergebnisse sind mit denen von pandapower praktisch identisch (Abweichung unter 0,01 % bei einer Prüfgrenze von 1 %). Eine separate [Komponentenrechnung](src/kurzschluss/sequences.py) prüft die Kurzschlussströme und die Strombilanz. Da beide Verfahren dieselben Eingangsdaten verwenden, erkennen sie eine falsche Annahme zur Erdung nicht.

## Grenzen und offene Punkte

- Niederohmige Erdung, Nullimpedanzen, Relaiswerte und Schalterzeiten sind Annahmen. Für eine reale Bewertung fehlen Messwerte, Wandlerdaten und geprüfte Geräteeinstellungen. Nahe 350 A können Gerätetoleranzen die Anregung beeinflussen. Die Zeitgeber starten bei null. Eine vorherige Anregung könnte die Zeitreserve verkürzen.
- Die netzseitige Abschaltung belegt keine Trennung des Parks. Der Einspeiseschutz an Knoten 39 und der lokale Niederspannungsschutz fehlen. Für die Sammelschiene 39 sind 0,50 s Abschaltzeit angesetzt.
- Der Vergleich umfasst die modellierten Knoten. Fehler direkt an den Schalterklemmen und der Strom bei Kontakttrennung wurden nicht untersucht. Bei einpoligen Fehlern wird nur der symmetrische Schalterstrom verglichen. Stoßstrom und thermische Beanspruchung bleiben hier offen. Ausgenommen sind auch zweipolige Fehler, Kabelschirm, Leiter-I²t bei Reserveabschaltung und Koordination mit Niederspannungssicherungen.
- Die Studie orientiert sich an IEC 60909-0:2016 und IEC 60255-151. Die Ergebnisse gelten für die Prüfpunkte und sind keine Anschluss- oder Einstellfreigabe. Normkonformitätsnachweis und vollständige Schutzkoordination liegen außerhalb des Studienumfangs.

## Reproduktion

Getestet unter Linux mit Python 3.13. Die Poppler-Werkzeuge `pdfinfo` und `pdftotext` werden nur für die PDF-Prüfung benötigt.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/reproduce.py
python -m pytest -q
```

Der Gesamtlauf erzeugt Tabellen, Grafiken und beide PDF-Berichte neu und prüft die Ausgabe. Vorhandene Ergebnisse prüft `python scripts/verify_delivery.py`. Das Referenznetz ist im pandapower-Paket enthalten.

## Projektstruktur

| Verzeichnis | Inhalt |
|---|---|
| [config](config/) und [data](data/) | Parameter, Pfadgruppen und Quellen |
| [src/kurzschluss](src/kurzschluss/) | Netzaufbau, Fehlerströme, Schutz und Betriebsmittel |
| [scripts](scripts/) und [tests](tests/) | Reproduktion, Darstellung und Prüfungen |
| [results](results/) | [Daten](results/data/), [Tabellen](results/tables/), [Grafiken](results/figures/) und [Berichte](results/reports/) |

## Quellen und Lizenz

Die [Eingangsdaten](data/QUELLEN.md) trennen Referenznetz, Herstellerangaben und Studienannahmen. Für den eigenen Code gilt die [MIT-Lizenz](LICENSE). Die [Hinweise zu Drittquellen](THIRD_PARTY.md) erläutern die Rechte Dritter.

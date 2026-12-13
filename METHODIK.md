# Kurzschlussrechnung, Schutzselektivität und Betriebsmittel

**Stand 13.12.2026** · Engin Yiğit

## Rechenweg

Die [Eingangsdaten](data/QUELLEN.md) und die [Konfiguration](config/study.toml) definieren die Modellstudie. Die [Installationshinweise](README.md#reproduktion) beschreiben die Python-Umgebung und die benötigten Poppler-Werkzeuge. Im Projektverzeichnis ausführen.

```bash
python scripts/reproduce.py
python -m pytest -q
```

Der [Gesamtlauf](scripts/reproduce.py) berechnet die Tabellen neu. Danach erstellt die [Ausgabe](scripts/presentation.py) aus den CSV-Dateien die Grafiken, beide Berichte und die README-Datei. Eine [Schnellprüfung](scripts/verify_delivery.py) kontrolliert die erzeugten Dateien und die lokalen Verweise. Änderungen an der Ergebnisdarstellung gehören in die Skripte.

[Netzaufbau](src/kurzschluss/model.py) → [Kurzschlussrechnung](src/kurzschluss/faults.py) und [Komponentenrechnung](src/kurzschluss/sequences.py) → [Einzelwerte](results/data/kurzschluss.csv), [Extremwerte](results/tables/extremwerte.csv) und [Handrechnung](results/tables/handrechnung.csv).

Jeder Fehler betrifft genau einen Knoten. Alle 71 Knoten werden für metallische dreipolige Fehler und einpolige Fehler gegen Erde untersucht. Die 240 Netz- und Fehlerkombinationen entstehen aus drei Netzstärken, vier PV-Leistungen (0 / 2,5 / 5 / 7,5 MVA), zwei Betriebsgrenzfällen und je einer dreipoligen bzw. neun einpoligen Varianten. Das Nullsystem beeinflusst den dreipoligen Kurzschluss nicht. Die 17.040 Zeilen beschreiben keine gleichzeitig auftretenden Fehler.

## Drei getrennte Aussagen

1. **Bemessungsgrößen im Modell.** [pandapower 3.3.0](https://pandapower.readthedocs.io/en/v3.3.0/shortcircuit/currents.html) verwendet die Ersatzspannungsquelle und verweist auf IEC 60909-0:2016. Der deutsche Bezug ist [DIN EN 60909-0:2016-12](https://www.dinmedia.de/de/norm/din-en-60909-0/259410088). Die Studie weist keine Normkonformität nach. Die Ausgabe [IEC 60909-0:2026](https://webstore.iec.ch/en/publication/68454) wurde nicht nachgerechnet.
2. **Rechenkontrolle.** Ein zweiter Rechenweg verwendet dieselben Eingangsdaten und Betragskonventionen, aber keine internen Netzmatrizen oder Ergebnisse von pandapower. Er prüft die numerische Umsetzung. Eine gute Übereinstimmung bestätigt weder die tatsächliche Erdung noch das reale Regelverhalten des Parks.
3. **Ströme an den Schutzorten.** Ein zusätzliches Zeigermodell berechnet die Ströme an den drei Schaltern. Der Park speist auch bei schwachem Netz ein. Diese Szenarien sind getrennt von den Grenzwerten des Ersatzspannungsverfahrens auszuwerten.

## Handrechnung für Knoten 190

Ohne Erzeugung liegt zwischen Knoten 39 und 190 ein einziger Strompfad. Die [manuell gruppierten Abschnitte](data/pfad_190.csv) umfassen 2,5953 km Freileitung, 0,8579 km Kabel mit 240 mm² und 16,838989 km Kabel mit 185 mm². Ein Test prüft die Reihenfolge der 30 Leitungen, Längen und längenbezogenen Impedanzen gegen das Referenznetz. Der skalare Rechenweg greift ausschließlich auf die drei Gruppen und die Studienparameter zu.

Für die Netzimpedanz gilt |ZQ| = c · Un² / Sk″. Mit R/X = 0,1 ergibt sich XQ = |ZQ| / √1,01 und RQ = 0,1 · XQ. Je Abschnitt wird der Widerstand im Minimalfall mit 1 + 0,004 · (θ − 20 °C) / K korrigiert. Die Faktoren betragen 1,52 für die Freileitung und 1,92 für die Kabel. Die Reaktanzen bleiben unverändert.

| Rechenschritt | Maximum | Minimum |
|---|---:|---:|
| c bei 20 kV | 1,10 | 1,00 |
| Sk″ am Einspeisepunkt in MVA | 180 | 120 |
| Netzimpedanz in Ω | 0,243231 + j2,432313 | 0,331679 + j3,316791 |
| Summe der Leitungsimpedanzen in Ω | 3,124063 + j2,896742 | 5,874872 + j2,896742 |
| Betrag der Gesamtimpedanz in Ω | 6,303769 | 8,782327 |
| Ik″ = c · 20 kV / (√3 · Betrag der Gesamtimpedanz) | 2,014938 kA | 1,314800 kA |

Die [Ergebnistabelle](results/tables/handrechnung.csv) enthält die Zwischenwerte mit bis zu zwölf signifikanten Stellen. Die zulässige relative Abweichung beträgt in dieser Studie 1 %.

## Komponenten und Prüfkriterien

Alle Impedanzen der unabhängigen Rechnung sind auf 20 kV bezogen. Das Mitsystem entsteht aus den gemeinsamen Pfaden vom Netz bis zu den Knoten, das Gegensystem hat dieselben Serienimpedanzen. Das Nullsystem wird über eine eigene Knotenleitwertmatrix einschließlich der halben Leitungskapazitäten an beiden Enden gelöst. Die Dreieckwicklung trennt die geerdete Unterspannungsseite vom Nullsystem der Mittelspannung. Die Transformatorimpedanz erhält den Faktor KT = 0,95 · cmax / (1 + 0,6 · xT) mit xT auf der eigenen Bemessungsbasis. Die Vergleichsrechnung nutzt wie der Kurzschlusslauf das π-Modell. Ein separater Test berücksichtigt zusätzlich den Magnetisierungszweig im Nullsystem.

Mit E = c · Un / √3 folgt der Netzbeitrag aus |E / Z₁| für drei Phasen und |3E / (2Z₁ + Z₀)| für den Erdschluss. Die Spannungsfaktoren stehen in der Reihenfolge Mittelspannung, Niederspannung in der Konfiguration. Die Niederspannungstoleranz beträgt 10 %. Die Rückrechnung der Ströme auf 0,4 kV erfolgt mit dem Übersetzungsverhältnis.

Für die Kontrolle von pandapower wird im Maximalfall der Betrag des über das Mitsystem übertragenen Umrichterstroms addiert. Im Minimalfall entfällt dieser Beitrag in Version 3.3.0. Die Implementierung ist im installierten Paket unter `shortcircuit/currents.py`, `shortcircuit/results.py`, `shortcircuit/kappa.py`, `build_branch.py` und `pd2ppc_zero.py` nachvollziehbar.

Für dreipolige Fehler prüft der zweite Rechenweg auch den Stoßstrom mit κ = 1,02 + 0,98 · exp(−3R/X). Nur der Netzanteil erhält den Faktor κ. Der thermische Vergleichswert über 1 s setzt einen konstanten Wechselstromanteil an. Mit b = 4 · f · t · ln(κ − 1) ergibt sich Ith = Ik″ · √(1 + 2 · (exp(b) − 1) / b). Dieser Wert dient der Rechenkontrolle. Für die spätere thermische Beanspruchung sind der Verlauf des PV-Beitrags und die tatsächliche Abschaltzeit maßgeblich. Bei einpoligen Fehlern liefert dieser Rechenweg in pandapower keine belastbaren ip- und Ith-Werte. Die entsprechenden Zellen enthalten `NA`.

## Zeigermodell für die Schutzorte

Für den maßgebenden Erdschluss an Knoten 32 prüft ein [separater Test](tests/test_faults.py) die Variante B im Maximalfall. Er reduziert das radiale Mittelspannungsnetz von den Enden zum Fehlerort und berechnet die Spannungen von dort zurück. Die Summenströme an Q265 und Q322 enthalten jeweils den kapazitiven Anteil am Schalterende. Aus Anfangs- und Dauerstrom der Erdüberstromstufe berechnet der Test beide Befehlszeiten und den verbleibenden Abstand nach 80 ms Schalterzeit. Die Vergleichsrechnung nutzt weder die Knotenmatrix noch den Zeitgeber des Schutzmodells.

Der Park wird als Stromquelle im Mitsystem mit dem angenommenen Winkel −arg(Z₁,PP) am Anschlusspunkt P modelliert. E wird für einen Fehler F um den komplexen Term Z₁,FP · Ipv ergänzt. Beim Erdschluss werden die drei Komponentennetze in Reihe geschaltet. Die entgegengesetzte Drehung von Mit- und Gegensystem an Dyn5 wird beim Rückbezug berücksichtigt. Siehe [SEL zu symmetrischen Komponenten und Transformatoren](https://cms-cdn.selinc.com/assets/Literature/Publications/Technical%20Papers/6902_SequenceComponent_BK_20190306_Web3.pdf?v=20200827-210334#page=5).

Die Auswertung prüft die komplexe Strombilanz an jedem Knoten in jedem System. Die Toleranz beträgt 10⁻⁸ kA auf der 20-kV-Seite. Ein weiterer Test prüft die Stromteilung für Fehler auf beiden Abgängen. Die Richtung der Leitungsdaten ist unabhängig von der Zählrichtung des Schutzes. Gezählt wird vom Einspeiseknoten zum Abgang. Die Beträge in der CSV enthalten keine Richtungsentscheidung.

| Spalten | Bedeutung |
|---|---|
| `fault`, `mode`, `strength`, `pv_mva`, `*_z0`, `bus` | Fehlerart, Grenzfall, Netzstärkefaktor, Parkleistung, drei Nullimpedanzfaktoren und Fehlerort |
| `ikss_ka`, `check_ka`, `ik_error_pct` | pandapower, unabhängige Betragsrechnung, Abweichung bezogen auf die Kontrollrechnung |
| `ip_ka`, `ith_ka`, `tk_s`, `ip_error_pct`, `ith_error_pct` | Dreipolige Vergleichswerte, Bezugsdauer und Abweichungen |
| `initial_*`, `sustained_*` | Zwei statische Annahmen zum Anfangs- und Dauerbeitrag gemäß [Eingangsdaten](data/QUELLEN.md). Keine dynamische Simulation |
| `*_fault_ka`, `*_balance_ka` | Fehlerstrom am jeweiligen Spannungspunkt und größter Restfehler der Knotenbilanzen |
| `*_<Schalter>_imax_ka`, `*_<Schalter>_3i0_ka` | Größter Phasenstrom und Betrag des Summenstroms am Schalter 265, 270 oder 322 |

Die Spalte `extreme` der Übersicht bezeichnet das räumliche Minimum oder Maximum innerhalb einer Spannungsebene für die Basisnetzstärke und unveränderte Nullimpedanzen. `mode` bezeichnet dagegen die Rechenbedingungen. Der Vergleich von Betrags- und Zeigermodell ist eine Modellsensitivität. Insbesondere bei aktiver PV im schwachen Netz sind verschiedene Ergebnisse zu erwarten.

An Knoten 190 ergibt der einpolige Maximalfall im Basisnetz mit 5 MVA und nominalem Z₀ zwei unterschiedliche Anfangsströme. In [kurzschluss.csv](results/data/kurzschluss.csv) stehen 1,275 kA in `ikss_ka` und 1,227 kA in `initial_fault_ka`. Der erste Wert enthält den betragsmäßig addierten PV-Beitrag aus dem Mitsystem. Der zweite berücksichtigt bei der Überlagerung auch die Phasenlage und den Erdrückweg über Z₀. Die Abweichung zwischen diesen Modellen fällt nicht unter die 1-%-Prüfung der Handrechnung ohne PV.

## Auswahl der Schutzorgane

Die [Schutzrechnung](src/kurzschluss/protection.py) ordnet jeden Fehler anhand des geschlossenen Strompfads zu. Der erwartete Schalter steht damit vor der Auswertung der Auslösezeiten fest. Die drei ungerichteten Relais messen jeweils die drei Phasenströme und den Betrag ihrer komplexen Summe (3I₀).

| Zone | Knoten | Hauptschutz | Zeitlich gestaffelte Reserve |
|---|---:|---|---|
| A bis einschließlich Knoten 34 und Seitenzweige vor Leitung 60 | 17 | 265 | außerhalb des Modells |
| A hinter Schalter 322, einschließlich Knoten 32 und 190 | 19 | 322 | 265 |
| B einschließlich Knoten 223 | 32 | 270 | außerhalb des Modells |

Die Sammelschiene 39 besitzt keinen modellierten Einspeiseschutz. Für die beiden 0,4-kV-Knoten 14 und 262 fehlen die örtlichen Schutzeinrichtungen. Alle drei Knoten bleiben in der Kurzschlussrechnung enthalten. Nur die 19 Knoten hinter Schalter 322 erlauben einen Nachweis des Zeitabstands zwischen zwei Stufen. Die übrigen 49 Mittelspannungsknoten dienen zur Kontrolle des Hauptschutzes und möglicher Fehlauslösungen.

## Vor der Auswertung gewählte Kriterien

Die Werte sind Studienannahmen. Die [Quellen](data/QUELLEN.md) und die maschinenlesbare [Konfiguration](config/study.toml) trennen sie von den Gerätedaten.

| Schalter | Phase in A | 3I₀ in A | Zeitmultiplikator A und B | Zeitmultiplikator C |
|---|---:|---:|---:|---:|
| 265 | 350 | 100 | 0,22 | 0,22 |
| 270 | 300 | 100 | 0,12 | 0,12 |
| 322 | 200 | 80 | 0,07 | 0,05 |

Die Phasenwerte ergeben sich aus dem höchsten Betriebsstrom ohne Park bei 1,02 pu, 25 % Reserve und Aufrundung auf 50 A. Die Erdüberstromstufen modellieren eine empfindlichere Erfassung des Rückstroms. Die symmetrische Lastflussrechnung kann Unsymmetrie und Wandlerfehler nicht absichern. Die längere Zeit an 265 gibt der nachgeordneten Stufe Vorrang. A bezeichnet den Betrieb ohne PV, B den 5-MVA-Park mit denselben Einstellungen. C verkürzt allein die Zeit von Schalter 322 bei gleicher Parkleistung. Damit lässt sich der Gewinn an Staffelzeit ohne Änderung der Ansprechwerte ermitteln.

Für M = I / Iₛ > 1 gilt t = 0,14 · TMS / (M^0,02 − 1). Die Rechnung begrenzt M bei 20, um die Kurve bei hohen Strömen nicht unbegrenzt fortzuschreiben. Bis einschließlich Iₛ läuft der Zeitgeber nicht. Jede Phase und das Summenstromelement haben eigene Zeitgeber. In den ersten 50 ms wird der Anteil Δt/t mit dem Anfangsstrom integriert, danach mit dem Dauerstrom. Erreicht der Anteil eins, ergeht der Befehl. Fällt der Strom zuvor unter den Ansprechwert, erfolgt kein Befehl. Der schnellste Kanal entscheidet. Die [Tests](tests/test_protection.py) prüfen zusätzlich den sofortigen Übergang zum Dauerstrom und die ungekappte Kennlinie.

- Die netzseitige Abschaltzeit umfasst den Relaisbefehl und 80 ms Schalterzeit. Die Projektgrenzen sind 1,50 s für den Hauptschutz und 2,00 s für die Reserve bei Ausfall der ersten Stufe.
- Der Zeitabstand ist der Befehlszeitpunkt der Reserve abzüglich der **bereits um 80 ms verlängerten** Abschaltzeit des Hauptschutzes. Gefordert sind danach noch 200 ms. Diese Reserve ersetzt keine Fehlerrechnung für konkrete Wandler und Relais.
- Ausbleibende oder verspätete Befehle, zu kleiner Zeitabstand und ein Fremdbefehl bis einschließlich des Abschaltzeitpunkts werden getrennt gezählt. Rückspeisung über 265 bei einem Fehler in B wird auch bei umgekehrter Stromrichtung bewertet. Eine Verringerung des Stroms allein gilt nicht als Schutzversagen.
- Bei einem Fehler zwischen Netzeinspeisung und Park trennt der Abgangsschalter nur die Netzseite. Für die vollständige Freischaltung fehlen Anlagenschutz, Entkupplungszeit und das Regelverhalten des Parks nach dem Schalten. Ein Inselbetrieb wurde nicht simuliert.

### Warum bleibt das Minimum konstant?

Bei einem Erdschluss an Knoten 32 im Maximalfall erreichen beide Summenstromstufen in den maßgebenden Varianten in beiden Zeitabschnitten M = 20. Dadurch entfällt die Abhängigkeit von der Stromhöhe. In Sekunden ergibt sich direkt

`Δt = 0,14 · (0,22 − TMS₃₂₂) / (20^0,02 − 1) − 0,080`.

Mit TMS 0,07 bzw. 0,05 folgen 260,103 bzw. 305,451 ms. Beide Raster erreichen diese Minima. Der Diagnosetest `python -m pytest -q -s tests/test_protection.py::test_timing_assumptions` ergibt im Hauptraster bei 50 ms Anfangsphase und bisheriger Einstellung ohne Begrenzung 248,56 ms. Auch dann bleibt der Abstand über 200 ms. Die konkrete Kennlinie muss am eingesetzten Gerät geprüft werden. Bei nominalem Netz und Z₀ betragen die Abstände der bisherigen Einstellung 280 ms bei 5 MVA und 275 ms bei 7,5 MVA.

## Kritische Parkleistung

Der [Suchlauf](src/kurzschluss/study.py) verfeinert jedes 0,25-MVA-Intervall auf 0,05 MVA. Auch zwischen zwei bestandenen Randpunkten kann sich das Ergebnis ändern. Die 151 Werte von 0 bis 7,5 MVA werden für beide Einstellsätze geprüft. Der Lastfluss rechnet jeden Punkt bei zwei Lastniveaus neu. Die linearen Komponentennetze liefern den komplexen Strom aus dem Netzanteil und dem mit der Parkleistung skalierten Umrichteranteil. Erst danach wird der Betrag gebildet. Direkte Vergleichsrechnungen prüfen die Überlagerung.

| Ergebnis | Bedeutung |
|---|---|
| [Betrieb](results/data/betrieb.csv) | Spannung, Auslastung und Phasenstrom an jedem Schutzort. Betriebsgrenzen bleiben vom Schutzurteil getrennt. |
| [Schutzfälle](results/tables/schutzfaelle.csv) | A, B und C bei Basisnetzstärke und nominalem Nullsystem. Zeiten in Sekunden. `inf` bedeutet kein Auslösebefehl bei unverändertem Fehler, `NA` keinen auswertbaren Zeitabstand. |
| [Suchlauf](results/data/schutzscan.csv) | Je Zeile 68 Fehlerorte. `min_gap_s` ist der kleinste Zeitabstand, `max_clear_s` die längste Hauptabschaltzeit, `max_backup_command_s` die längste Befehlszeit der Reserve. |
| [Wechsel](results/tables/wechsel.csv) | Jedes Intervall mit Wechsel des Einzelkriteriums, einschließlich Rückkehr in den zulässigen Bereich. Ohne Wechsel enthält die Datei nur die Kopfzeile. |
| [Leistungsgrenzen](results/tables/grenzleistung.csv) | Je Einstellsatz, Netzstärke und Nullsystem werden beide Fehlerarten und beide Grenzfälle zusammengefasst. `first_failed_mva` ist der erste geprüfte Wert mit Schutzverletzung. `NA` bedeutet keine gefundene Verletzung. `largest_passing_mva` ist der höchste gemeinsam bestandene Prüfpunkt. Eine durchgehende Freigabe zwischen Stützstellen oder über das Raster hinaus lässt sich daraus nicht ableiten. |

## Zusatzlauf bis 16 MVA

Eine Vorprüfung nach Abschluss der Hauptstudie ließ weitere Betriebsschwellen oberhalb von 7,5 MVA erwarten. Für die [Zusatzanalyse](src/kurzschluss/sensitivity.py) wurde deshalb ein eigenes Raster mit 65 Punkten von 0 bis 16 MVA in Schritten von 0,25 MVA festgelegt. Die Schwellen, das Hauptraster, die vier PV-Leistungen der Kurzschlusstabelle und der Vergleich A/B/C blieben unverändert. Die Ergebnisse sind bedingte Beobachtungen an Stützstellen. Eine andere Spannungsregelung, etwa Q(U), wurde nicht simuliert.

### Lastfluss und Anregung im Betrieb

Die [260 Lastflüsse](results/data/zusatz_betrieb.csv) kombinieren die Lastfaktoren 0,1 und 0,6 mit 1,00 und 1,02 pu an Knoten 39. Für jede Kombination enthält die [Grenztabelle](results/tables/zusatz_grenzen.csv) zwölf Kriterien. `previous_mva` und `pv_mva` begrenzen den beobachteten Übergang. `violation` bezeichnet den Eintritt und `recovery` die Rückkehr. Bei `initial_violation` ist schon der Punkt ohne PV verletzt. Bei `no_violation` enthält das linke Wertepaar den letzten Prüfpunkt. Die Auswertung vergleicht ungerundete Werte, Gleichheit ist zulässig.

- **Lastreserve.** Für Q265 gilt 1,25 · I ≤ 350 A. Oberhalb von 280 A fehlt die geforderte Reserve. Bei Lastfaktor 0,1 tritt das bei beiden Sollwerten erstmals bei 11,75 MVA auf.
- **Phasenanregung.** Erst oberhalb von 350 A läuft der Zeitgeber. Ein negatives `p_265_mw` bedeutet Rückspeisung zum Netz. Das ungerichtete Relais bewertet den Strombetrag. Für konstanten Betriebsstrom ab Zeitgeberstand null ergibt die inverse Kennlinie mit TMS 0,22 die Befehlszeit `trip_265_s`. Die Öffnungszeit `clear_265_s` enthält zusätzlich 80 ms. Ohne Anregung stehen beide auf `inf`. Wegen des kleinen Nenners der inversen Kennlinie nahe M = 1 reagieren die Zeiten dort besonders stark auf Stromänderungen. Geräte- und Messabweichungen können auch darüber entscheiden, ob die Stufe überhaupt anregt. Solche Abweichungen sind nicht modelliert. Die Werte unterstellen, dass der Strom trotz bereits überlasteter Leitung 59 bestehen bleibt.
- **Ausgangszustand.** Bei Lastfaktor 0,6 und 1,00 pu überschreitet Q270 schon ohne PV mit 241,36 A die Reservegrenze von 240 A. Bei 1,02 pu fließen ohne PV und bei gleicher Last 236,27 A. Daraus ergeben sich mit 25 % Reserve und Aufrundung auf 50 A die gewählten 300 A. Die Einstellung bleibt im Zusatzlauf unverändert. Q270 regt bei 1,00 pu an keinem Prüfpunkt an.

### Fehlerfälle bei gleicher Parkleistung

Der [Fehlersuchlauf](results/data/zusatz_schutzscan.csv) verwendet die Ersatzspannungsquelle und durchläuft das Raster einmal unabhängig von den vier Lastflusskombinationen. 65 Leistungen × 3 Netzstärken × 2 Grenzfälle × 2 Einstellsätze × (1 dreipoliger Fall + 9 Erdschlussvarianten) ergeben 7.800 Zeilen. Jede Zeile umfasst 68 Fehlerorte, davon 19 mit zwei Schutzstufen. Auch betrieblich unzulässige Punkte bleiben enthalten. Die [Wechseltabelle](results/tables/zusatz_wechsel.csv) bleibt bis auf die Kopfzeile leer.

Die Zeitgeber beginnen bei jedem Fehler bei null. Eine vorherige Anregung durch Rückspeisung geht nicht ein. Ein zu Beginn bereits teilweise abgelaufener Zeitgeber kann den verbleibenden Abstand verkürzen. Die [Tests](tests/test_sensitivity.py) prüfen unter anderem Übergänge, Punkte im gemeinsamen Bereich und den Endpunkt bei 16 MVA.

### Rückspeisung bei dreipoligem Fehler in Abgang B

Der [Test für Q265](tests/test_sensitivity.py) vergleicht den komplexen Zweigstrom mit dem zum Einspeiseknoten gerichteten Parkbeitrag. Bei 20 kV beträgt sein Dauerwert in kA für eine Parkleistung S in MVA `I = S / (√3 · 20)`. Während der ersten 50 ms gilt der Faktor 175 / 158,8. Für die ungerichtete Phasenstufe zählt der Betrag.

| Zeitabschnitt | Letzter Prüfpunkt bis 350 A | Erster Prüfpunkt über 350 A |
|---|---:|---:|
| Erste 50 ms | 11,00 MVA | 11,25 MVA |
| Danach bei fortbestehendem Fehler | 12,00 MVA | 12,25 MVA |

Bei 16 MVA sinkt der Strom nach 50 ms von 509,0 auf 461,9 A. Der bis dahin erreichte Zeitanteil bleibt erhalten. Bei anfangs leerem Zeitgeber ergäbe sich bei fortbestehendem Fehler ein Befehl von Q265 nach 5,519 s. Q270 öffnet einschließlich Schalterzeit spätestens nach 0,592 s. Das ist ein Vergleich zwischen zwei Abgängen. Der geforderte Staffelabstand von 200 ms gilt für Q322 und Q265 in Abgang A.

Der Test prüft 65 Leistungen, 32 Fehlerorte, drei Netzstärken und beide Grenzfälle mit der bisherigen Einstellung. Die Anpassung betrifft allein Q322. Die Zeitwerte lassen sich mit `python -m pytest -q -s tests/test_sensitivity.py::test_reverse_pickup_on_feeder_b` ausgeben. Die genannten Schwellen gelten ausschließlich für dreipolige Fehler in B. Erdschlüsse und die Rückspeisung im störungsfreien Betrieb werden getrennt ausgewertet.

## Beanspruchung der Betriebsmittel

Die Auswertung verwendet ausschließlich die 151 Leistungen der Hauptstudie. Der höchste symmetrische Schalterstrom bei dreipoligen Fehlern beträgt an Q270 6,101 kA über die modellierten Fehlerorte. Der Vergleich erfasst weder einen zusätzlichen Klemmenkurzschluss noch den tatsächlichen Strom bei Kontakttrennung. Für Knoten 39 ist kein Einspeiseschutz modelliert. Die angenommene Abschaltzeit folgt daher nicht aus der Staffelung. Für Leitung 60 zählt die Hauptabschaltung. Leiter-I²t bei Reserveabschaltung, zweipolige Fehler und die Koordination mit Niederspannungssicherungen sind außerhalb des Umfangs.

Die [Berechnung](src/kurzschluss/duty.py) vergleicht den größeren der beiden symmetrischen Phasenstrombeträge mit dem Ausschaltvermögen. Das ist eine Vorprüfung ohne Nachweis des Gleichanteils bei Kontakttrennung und der wiederkehrenden Spannung. Für den dreipoligen Stoßwert wird die Netzspitze √2 · κ · Iₙₑₜ mit dem Betrag der lokalen PV-Komponente multipliziert mit 300/175 addiert. Beide Spitzen werden konservativ als gleichzeitig angesetzt. Die 20-kV-Sammelschiene wird für einen Fehler direkt an Knoten 39 und eine angenommene Abschaltzeit von 0,50 s geprüft.

Für die dreipolige thermische Beanspruchung wird das Quadrat des lokalen Effektivstroms bis zur netzseitigen Trennung abschnittsweise integriert. Hinzu kommt der abklingende Gleichanteil des Netzes gemäß der obigen Formel. Bei Kabel 60 wird der Strom am Schalter 322 angesetzt. Die Vergleichsgrenze ist der Leiterwert 17,39² · 1 s in kA²s. Der Schirm ist nicht erfasst. Für Schaltgeräte werden Kurzzeitstrom und Bezugsdauer der Vergleichsvariante verwendet. Das I²t-Kriterium ist eine energetische Vorprüfung. Die Zeitgrenze wird getrennt geprüft.

[Betriebsmittel](results/tables/betriebsmittel.csv) enthält je Kriterium das Maximum über die geprüften Leistungen und relevanten Fehlerorte. `ac` und `peak` sind in kA, `energy` in kA²s und `duration` in s angegeben. `within` bezieht sich nur auf das jeweilige Kriterium. Für einpolige Fehler wird ausschließlich der symmetrische Phasenstrom an den drei Schaltern geprüft. Für Stoßstrom und thermische Beanspruchung dieser Fehlerart bleibt die Bewertung offen. Bewertet werden die modellierten Knoten ohne zusätzliche Fehler unmittelbar an den Schalterklemmen. Die Ergebnisse sind keine Freigabe von Betriebsmitteln oder Schutzeinstellungen.

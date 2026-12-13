# Kurzschlussrechnung, Schutzselektivität und Betriebsmittel

**Stand: 13. Dezember 2026** | Engin Yiğit

## Rechenweg

Die [Eingangsdaten](data/QUELLEN.md) und die [Konfiguration](config/study.toml) legen den Aufbau des Netzes und die Parameter der Modellstudie fest. Die [Installationshinweise](README.md#reproduktion) beschreiben die Python-Umgebung und die Poppler-Werkzeuge für die PDF-Prüfung. Im Projektverzeichnis lassen sich die Ergebnisse mit folgenden Befehlen erzeugen und prüfen.

```bash
python scripts/reproduce.py
python -m pytest -q
```

Der [Gesamtlauf](scripts/reproduce.py) berechnet die Tabellen neu, aus denen das [Ausgabeskript](scripts/presentation.py) die Grafiken und beide Berichte erstellt. Die Prüfung mit [`scripts/verify_delivery.py`](scripts/verify_delivery.py) kontrolliert die Ergebnisse und die lokalen Verweise. Die README wird von Hand gepflegt.

Auf den [Netzaufbau](src/kurzschluss/model.py) folgen die [Kurzschlussrechnung](src/kurzschluss/faults.py) und die [Komponentenrechnung](src/kurzschluss/sequences.py). Die Tabellen enthalten die [Einzelwerte](results/data/kurzschluss.csv), die [Extremwerte](results/tables/extremwerte.csv) und die [Handrechnung](results/tables/handrechnung.csv).

Für jeden der 71 Knoten werden metallische dreipolige Kurzschlüsse und einpolige Fehler gegen Erde einzeln berechnet. Die Studie kombiniert drei Netzstärken, vier Parkleistungen (0, 2,5, 5 und 7,5 MVA) und zwei Grenzfälle. Da das Nullsystem den dreipoligen Kurzschluss nicht beeinflusst, stehen je Kombination einem dreipoligen Fall neun Erdschlussvarianten gegenüber. Damit ergeben sich 240 Fälle je Knoten und insgesamt 17.040 einzeln betrachtete Fehler.

## Drei getrennte Aussagen

1. Für die Bemessungsgrößen verwendet [pandapower 3.3.0](https://pandapower.readthedocs.io/en/v3.3.0/shortcircuit/currents.html) das Ersatzspannungsquellenverfahren und verweist auf IEC 60909-0:2016. Der deutsche Bezug ist [DIN EN 60909-0:2016-12](https://www.dinmedia.de/de/norm/din-en-60909-0/259410088).
2. Zur numerischen Kontrolle verwendet die Komponentenrechnung dieselben Eingaben und Betragskonventionen, ohne auf interne Netzmatrizen oder Ergebnisse von pandapower zurückzugreifen.
3. Für die Schutzbewertung berechnet ein Zeigermodell die Ströme an den drei Schaltern. Da der Park hier auch bei schwachem Netz einspeist, sind diese Ergebnisse getrennt von den Grenzwerten des Ersatzspannungsquellenverfahrens zu betrachten.

## Handrechnung für Knoten 190

Ohne Erzeugung führt ein einziger Strompfad von Knoten 39 zu Knoten 190. Die [nach Leitungstyp gruppierten Abschnitte](data/pfad_190.csv) umfassen 2,595 km Freileitung, 0,8579 km Kabel mit 240 mm² und 16,84 km Kabel mit 185 mm². Ein Test vergleicht Reihenfolge, Längen und längenbezogene Impedanzen der 30 Leitungen mit dem Referenznetz. In die skalare Handrechnung gehen nur die drei Gruppen und die Studienparameter ein.

Für die Netzimpedanz gilt |ZQ| = c · Un² / Sk″. Aus R/X = 0,1 folgen XQ = |ZQ| / √1,01 und RQ = 0,1 · XQ. Im Minimalfall wird der Widerstand jedes Abschnitts mit dem Temperaturfaktor 1 + 0,004 · (θ − 20 °C) / K multipliziert. Dieser Faktor beträgt 1,52 für die Freileitung und 1,92 für die Kabel, während die Reaktanzen unverändert bleiben.

| Rechenschritt | Maximum | Minimum |
|---|---:|---:|
| c bei 20 kV | 1,10 | 1,00 |
| Sk″ am Einspeisepunkt in MVA | 180 | 120 |
| Netzimpedanz in Ω | 0,2432 + j2,432 | 0,3317 + j3,317 |
| Summe der Leitungsimpedanzen in Ω | 3,124 + j2,897 | 5,875 + j2,897 |
| Betrag der Gesamtimpedanz in Ω | √39,74 ≈ 6,304 | √77,13 ≈ 8,782 |
| Ik″ = c · 20 kV / (√3 · Betrag der Gesamtimpedanz) | 2,015 kA | 1,315 kA |

Für den Betrag der Gesamtimpedanz werden Real- und Imaginärteile getrennt addiert und anschließend die Wurzel aus der Summe ihrer Quadrate gezogen. Die Rechnung verwendet die ungerundeten [Zwischenwerte](results/tables/handrechnung.csv), weshalb die letzte Stelle beim Nachrechnen mit Tabellenwerten abweichen kann. Handrechnung und pandapower liefern praktisch identische Ergebnisse (Abweichung unter 0,01 % bei einer Prüfgrenze von 1 %).

## Komponenten und Prüfkriterien

Die Komponentenrechnung bezieht alle Impedanzen auf 20 kV. Die gemeinsamen Pfade von der Einspeisung zu den Knoten bestimmen das Mitsystem, während das Gegensystem dieselben Serienimpedanzen erhält. Für das Nullsystem wird eine eigene Knotenleitwertmatrix gebildet, die an beiden Leitungsenden jeweils die halbe Leitungskapazität berücksichtigt. Die Dreieckwicklung trennt die geerdete Unterspannungsseite vom Nullsystem der Mittelspannung.

Für die Transformatorimpedanz gilt der Korrekturfaktor KT = 0,95 · cmax / (1 + 0,6 · xT), wobei sich xT auf die Bemessungsgrößen des Transformators bezieht. Beide Rechenwege verwenden das π-Modell. Ein separater Test berücksichtigt zusätzlich den Magnetisierungszweig im Nullsystem.

Mit E = c · Un / √3 beträgt der Netzbeitrag beim dreipoligen Kurzschluss |E / Z₁| und beim Erdschluss |3E / (2Z₁ + Z₀)|. Die Konfiguration nennt zuerst den Spannungsfaktor für die Mittelspannung, dann den für die Niederspannung mit einer Toleranz von 10 %. Die Ströme auf der 0,4-kV-Seite ergeben sich aus dem Übersetzungsverhältnis.

Für den Vergleich mit pandapower wird im Maximalfall der Betrag des über das Mitsystem übertragenen Umrichterstroms addiert, während dieser Beitrag im Minimalfall entfällt. In Version 3.3.0 lässt sich die Umsetzung in `shortcircuit/currents.py`, `shortcircuit/results.py`, `shortcircuit/kappa.py`, `build_branch.py` und `pd2ppc_zero.py` nachvollziehen.

Bei dreipoligen Fehlern prüft die Komponentenrechnung auch den Stoßstrom, wobei nur der Netzanteil den Faktor κ = 1,02 + 0,98 · exp(−3R/X) erhält. Für den thermischen Vergleichswert über 1 s bleibt der Wechselstromanteil konstant. Mit b = 4 · f · t · ln(κ − 1) ergibt sich Ith = Ik″ · √(1 + 2 · (exp(b) − 1) / b). Dieser Wert dient der Rechenkontrolle, während für die thermische Beanspruchung der zeitliche Verlauf des PV-Beitrags und die Abschaltzeit maßgeblich sind. Da pandapower hier für einpolige Fehler keine belastbaren Werte für ip und Ith liefert, enthalten die betreffenden Zellen `NA`.

## Zeigermodell für die Schutzorte

Für den maßgebenden Erdschluss an Knoten 32 prüft ein [separater Test](tests/test_faults.py) die Variante B im Maximalfall. Er reduziert das radiale Mittelspannungsnetz von den Enden zum Fehlerort und berechnet von dort aus die Spannungen zurück. Die Summenströme an Q265 und Q322 enthalten jeweils den kapazitiven Anteil am Schalterende. Aus Anfangs- und Dauerstrom der Erdüberstromstufen ergeben sich beide Befehlszeiten und der verbleibende Abstand nach 80 ms Schalterzeit. Die Vergleichsrechnung kommt ohne die Knotenmatrix und den Zeitgeber des Schutzmodells aus.

Der Park speist als Stromquelle im Mitsystem mit dem angenommenen Winkel −arg(Z₁,PP) am Anschlusspunkt P ein. Bei einem Fehler am Ort F kommt zu E der komplexe Term Z₁,FP · Ipv hinzu. Beim Erdschluss liegen die drei Komponentennetze in Reihe. Die Rückrechnung für Dyn5 berücksichtigt die [entgegengesetzte Drehung von Mit- und Gegensystem](https://cms-cdn.selinc.com/assets/Literature/Publications/Technical%20Papers/6902_SequenceComponent_BK_20190306_Web3.pdf?v=20200827-210334#page=5).

Für die komplexe Strombilanz an jedem Knoten und in jedem Komponentensystem gilt auf der 20-kV-Seite eine Toleranz von 10⁻⁸ kA. Ein weiterer Test prüft die Stromteilung bei Fehlern auf beiden Abgängen. Unabhängig von der Orientierung der Leitungsdaten zählt der Strom vom Einspeiseknoten zum Abgang positiv. Die gespeicherten Beträge allein geben keine Stromrichtung an.

| Spalten | Bedeutung |
|---|---|
| `fault`, `mode`, `strength`, `pv_mva`, `*_z0`, `bus` | Fehlerart, Grenzfall, Netzstärkefaktor, Parkleistung, drei Nullimpedanzfaktoren und Fehlerort |
| `ikss_ka`, `check_ka`, `ik_error_pct` | pandapower, unabhängige Betragsrechnung, Abweichung bezogen auf die Kontrollrechnung |
| `ip_ka`, `ith_ka`, `tk_s`, `ip_error_pct`, `ith_error_pct` | Dreipolige Vergleichswerte, Bezugsdauer und Abweichungen |
| `initial_*`, `sustained_*` | Zwei statische Annahmen zum Anfangs- und Dauerbeitrag gemäß [Eingangsdaten](data/QUELLEN.md). Keine dynamische Simulation |
| `*_fault_ka`, `*_balance_ka` | Fehlerstrom am jeweiligen Spannungspunkt und größter Restfehler der Knotenbilanzen |
| `*_<Schalter>_imax_ka`, `*_<Schalter>_3i0_ka` | Größter Phasenstrom und Betrag des Summenstroms am Schalter 265, 270 oder 322 |

Die Spalte `extreme` bezeichnet das räumliche Minimum oder Maximum einer Spannungsebene im Basisnetz mit nominalen Nullimpedanzen, während `mode` den Grenzfall der Rechnung angibt. Besonders bei schwachem Netz und aktiver PV hängt das Ergebnis davon ab, wie der Umrichterbeitrag eingeht.

Beim Erdschluss an Knoten 190 im Maximalfall mit 5 MVA und nominalem Z₀ zeigen die [Einzelwerte](results/data/kurzschluss.csv) diesen Unterschied. Im Basisnetz addiert pandapower den Betrag des PV-Beitrags aus dem Mitsystem zum Netzbeitrag und erhält 1,275 kA (`ikss_ka`). Das Zeigermodell berücksichtigt bei der Überlagerung auch die Phasenlage und den Erdrückweg über Z₀ und liefert anfangs 1,227 kA (`initial_fault_ka`). Die Prüfgrenze von 1 % gilt für die Handrechnung ohne PV und damit für einen anderen Vergleich.

## Auswahl der Schutzorgane

Die [Schutzrechnung](src/kurzschluss/protection.py) ordnet jeden Fehler anhand des geschlossenen Strompfads einem Schalter zu, bevor sie die Auslösezeiten vergleicht. Die drei ungerichteten Relais messen jeweils die drei Phasenströme und den Betrag ihrer komplexen Summe (3I₀).

| Zone | Knoten | Hauptschutz | Zeitlich gestaffelte Reserve |
|---|---:|---|---|
| A bis einschließlich Knoten 34 und Seitenzweige vor Leitung 60 | 17 | Q265 | außerhalb des Modells |
| A hinter Q322, einschließlich Knoten 32 und 190 | 19 | Q322 | Q265 |
| B einschließlich Knoten 223 | 32 | Q270 | außerhalb des Modells |

Nur an den 19 Knoten hinter Q322 lässt sich der Zeitabstand zwischen Haupt- und Reserveschutz bestimmen. An den übrigen 49 Fehlerorten in den Abgängen werden der Hauptschutz und mögliche Fehlauslösungen geprüft. Die Kurzschlussrechnung umfasst zusätzlich die Sammelschiene 39 und die beiden 0,4-kV-Knoten 14 und 262.

## Vor der Auswertung gewählte Kriterien

Die [Quellen](data/QUELLEN.md) und die [Konfiguration](config/study.toml) unterscheiden die gewählten Einstellungen von den Herstellerangaben.

| Schalter | Phase in A | 3I₀ in A | Zeitmultiplikator A und B | Zeitmultiplikator C |
|---|---:|---:|---:|---:|
| Q265 | 350 | 100 | 0,22 | 0,22 |
| Q270 | 300 | 100 | 0,12 | 0,12 |
| Q322 | 200 | 80 | 0,07 | 0,05 |

Für die Phasenstufen wird der höchste Betriebsstrom ohne Park bei 1,02 pu um 25 % erhöht und auf die nächsten 50 A aufgerundet. Die Erdüberstromstufen erfassen den Rückstrom empfindlicher, während die längere Auslösezeit an Q265 der nachgeordneten Stufe Vorrang gibt.

Variante A beschreibt den Betrieb ohne PV, Variante B den 5-MVA-Park mit denselben Einstellungen. In Variante C sinkt bei gleicher Parkleistung allein der Zeitmultiplikator (TMS) von Q322. Dadurch lässt sich der Gewinn an Staffelzeit bei unveränderten Ansprechwerten bestimmen.

Für M = I / Iₛ > 1 gilt t = 0,14 · TMS / (M^0,02 − 1). Die Rechnung begrenzt das Stromvielfache M auf 20, damit die Kennlinie bei hohen Strömen nicht unbegrenzt fortgeschrieben wird. Bis einschließlich Iₛ läuft der Zeitgeber nicht. Jede Phase und das Summenstromelement haben eigene Zeitgeber, die in den ersten 50 ms den Zeitanteil Δt/t mit dem Anfangsstrom integrieren, danach mit dem Dauerstrom. Der erste Kanal, dessen aufsummierter Anteil eins erreicht, gibt den Auslösebefehl. Fällt der Strom vorher unter den Ansprechwert, bleibt der Befehl aus. Die [Tests](tests/test_protection.py) prüfen auch den sofortigen Übergang zum Dauerstrom und die Kennlinie ohne Begrenzung.

- Zur Befehlszeit kommen 80 ms Schalterzeit hinzu. Für die netzseitige Abschaltung gelten höchstens 1,50 s beim Hauptschutz und 2,00 s bei Ausfall der ersten Stufe und Abschaltung durch die Reserve.
- Vom möglichen Befehlszeitpunkt der Reserve wird die Abschaltzeit des Hauptschutzes einschließlich der 80 ms Schalterzeit abgezogen. Danach müssen mindestens 200 ms verbleiben.
- Die Auswertung zählt ausbleibende und verspätete Befehle, zu kleine Zeitabstände und Fremdbefehle bis einschließlich des Abschaltzeitpunkts getrennt. Bei Fehlern in B erfasst sie auch die Rückspeisung über Q265, weil das Relais unabhängig von der Stromrichtung anspricht. Ein geringerer Strom allein belegt noch kein Schutzversagen.

### Warum bleibt das Minimum konstant?

Beim Erdschluss an Knoten 32 im Maximalfall erreichen beide Summenstromstufen in den maßgebenden Varianten während beider Zeitabschnitte M = 20. Dadurch hängt der Zeitabstand nur noch von den Zeitmultiplikatoren und der Schalterzeit ab. In Sekunden gilt

`Δt = 0,14 · (0,22 − TMS₃₂₂) / (20^0,02 − 1) − 0,080`.

Mit TMS 0,07 bzw. 0,05 ergeben sich in der Hauptstudie und der Zusatzstudie dieselben Minima von 260 bzw. 305 ms. Ohne Begrenzung der Kennlinie sinkt das erste Minimum in der Hauptstudie auf 249 ms und bleibt damit über 200 ms. Der Test `python -m pytest -q -s tests/test_protection.py::test_timing_assumptions` gibt diesen Wert für die bisherige Einstellung und 50 ms Anfangsphase aus. Bei nominaler Netzstärke und nominalem Z₀ beträgt der Abstand mit der bisherigen Einstellung 280 ms bei 5 MVA und 275 ms bei 7,5 MVA.

## Kritische Parkleistung

Die [Hauptstudie](src/kurzschluss/study.py) unterteilt jedes Intervall von 0,25 MVA in Schritte von 0,05 MVA, weil sich das Ergebnis auch zwischen zwei bestandenen Prüfpunkten ändern kann. Für jede der 151 Leistungen von 0 bis 7,5 MVA prüft die Schutzrechnung beide Einstellsätze und der Lastfluss zwei Lastniveaus.

In den linearen Komponentennetzen wird zunächst der mit der Parkleistung skalierte Umrichteranteil zum komplexen Netzstrom addiert. Erst aus dieser Summe wird der Betrag gebildet. Direkte Vergleichsrechnungen prüfen die Überlagerung.

| Ergebnis | Bedeutung |
|---|---|
| [Betrieb](results/data/betrieb.csv) | Spannung, Auslastung und Phasenstrom an jedem Schutzort. Die Betriebsgrenzen werden getrennt von der Schutzfunktion bewertet. |
| [Schutzfälle](results/tables/schutzfaelle.csv) | Varianten A, B und C im Basisnetz bei nominalem Z₀, Zeiten in Sekunden. `inf` bedeutet, dass bei unverändertem Fehler kein Auslösebefehl erfolgt. Bei `NA` lässt sich kein Zeitabstand bestimmen. |
| [Schutzverhalten](results/data/schutzscan.csv) | Jede Zeile umfasst 68 Fehlerorte. `min_gap_s` ist der kleinste Zeitabstand, `max_clear_s` die längste Abschaltzeit des Hauptschutzes und `max_backup_command_s` die längste Befehlszeit der Reserve. |
| Wechsel | Erfasst werden Übergänge in beide Richtungen für jedes Einzelkriterium. Es trat kein Wechsel auf. |
| [Leistungsgrenzen](results/tables/grenzleistung.csv) | Je Einstellsatz, Netzstärke und Nullsystem werden beide Fehlerarten und Grenzfälle zusammengefasst. `first_failed_mva` bezeichnet die erste geprüfte Leistung mit Schutzverletzung, `NA` das Ausbleiben einer Verletzung. `largest_passing_mva` ist die höchste Leistung, bei der alle Kriterien erfüllt sind. |

## Zusatzstudie bis 16 MVA

Die [Zusatzstudie](src/kurzschluss/sensitivity.py) untersucht, welche Betriebsgrenze oberhalb von 7,5 MVA zuerst überschritten wird. Dazu variiert sie die Parkleistung von 0 bis 16 MVA in Schritten von 0,25 MVA und verwendet dieselben Kriterien wie die Hauptstudie. Die vier Parkleistungen der Kurzschlusstabelle und der Vergleich der Varianten A, B und C bleiben unverändert.

### Lastfluss und Anregung im Betrieb

Die [260 Lastflüsse](results/data/zusatz_betrieb.csv) kombinieren die Lastfaktoren 0,1 und 0,6 mit den Spannungssollwerten 1,00 und 1,02 pu an Knoten 39. Der Park speist mit cos φ = 1 ohne Blindleistungsregelung ein. Für jede Kombination enthält die [Grenztabelle](results/tables/zusatz_grenzen.csv) zwölf Kriterien, die anhand der ungerundeten Werte geprüft werden. Gleichheit ist zulässig.

Die beiden Leistungen `previous_mva` und `pv_mva` begrenzen den beobachteten Übergang. Dabei bezeichnet `violation` die Überschreitung und `recovery` die Rückkehr in den zulässigen Bereich. Bei `initial_violation` ist das Kriterium schon ohne PV verletzt, bei `no_violation` enthält das linke Wertepaar den letzten Prüfpunkt.

Für 25 % Lastreserve an Q265 muss 1,25 · I ≤ 350 A gelten. Bei geringer Last überschreitet der Betriebsstrom die zugehörige Grenze von 280 A bei beiden Sollwerten erstmals bei 11,75 MVA. Bei 1,00 pu ist dies die erste Verletzung, während bei 1,02 pu die Spannung an Knoten 34 bereits bei 9,50 MVA über 1,05 pu steigt.

Die ungerichtete Phasenstufe von Q265 regt erst oberhalb von 350 A an, weil für sie der Strombetrag maßgeblich ist. An allen 15 Punkten mit Anregung zeigt ein negatives `p_265_mw` die Rückspeisung zum Netz an, und Leitung 59 ist bereits überlastet. Bei konstantem Strom ergibt die inverse Kennlinie mit TMS 0,22 die Befehlszeit `trip_265_s`. Die Öffnungszeit `clear_265_s` enthält zusätzlich 80 ms Schalterzeit. Ohne Anregung stehen beide Werte auf `inf`.

Bei der ersten Anregung mit 14,25 MVA (1,00 pu) bzw. 14,50 MVA (1,02 pu) würde Q265 nach 228 bzw. 214 s öffnen, sofern der Strom trotz Überlastung bestehen bleibt. Nahe M = 1 reagieren die Zeiten besonders stark auf Stromänderungen, weil der Nenner der inversen Kennlinie sehr klein wird.

Bei Lastfaktor 0,6 regt Q265 an keinem Prüfpunkt an. Bei 1,02 pu sind alle Betriebskriterien erfüllt. Ohne PV fließen dann durch Q270 236,3 A, woraus sich mit 25 % Reserve und Aufrundung auf 50 A ein Ansprechwert von 300 A ergibt. Diese Einstellung gilt auch bei 1,00 pu. Dort fließen bereits ohne PV 241,4 A durch Q270. An allen 65 Prüfpunkten liegt der Strom über der Reservegrenze von 240 A, aber unter dem Ansprechwert von 300 A.

### Fehlerfälle bei gleicher Parkleistung

Die [Fehlerrechnung](results/data/zusatz_schutzscan.csv) verwendet die Ersatzspannungsquelle und ist deshalb unabhängig von den vier Kombinationen aus Spannungssollwert und Lastfaktor. Aus 65 Leistungen × 3 Netzstärken × 2 Grenzfällen × 2 Einstellsätzen × (1 dreipoliger Fall + 9 Erdschlussvarianten) ergeben sich 7.800 Zeilen. Jede Zeile umfasst 68 Fehlerorte, davon 19 mit zwei Schutzstufen. Auch an betrieblich unzulässigen Punkten bleibt die Staffelung erhalten. Die [Tests](tests/test_sensitivity.py) prüfen die Übergänge, gemeinsame Prüfpunkte beider Studien und den Endpunkt bei 16 MVA.

### Rückspeisung bei dreipoligem Fehler in Abgang B

Der [Test für Q265](tests/test_sensitivity.py) vergleicht den komplexen Zweigstrom mit dem zum Einspeiseknoten gerichteten Parkbeitrag. Bei 20 kV beträgt sein Dauerwert in kA für eine Parkleistung S in MVA `I = S / (√3 · 20)`. Während der ersten 50 ms gilt der Faktor 175 / 158,8. Für die ungerichtete Phasenstufe zählt der Betrag.

| Zeitabschnitt | Letzter Prüfpunkt bis 350 A | Erster Prüfpunkt über 350 A |
|---|---:|---:|
| Erste 50 ms | 11,00 MVA | 11,25 MVA |
| Danach bei fortbestehendem Fehler | 12,00 MVA | 12,25 MVA |

Bei 16 MVA sinkt der Strom nach 50 ms von 509 auf 462 A, wobei der bereits erreichte Zeitanteil erhalten bleibt. Q270 öffnet einschließlich Schalterzeit spätestens nach 0,592 s, während Q265 bei fortbestehendem Fehler erst nach 5,52 s den Befehl gäbe. Dieser Vergleich betrifft zwei verschiedene Abgänge. Der geforderte Staffelabstand von 200 ms gilt für Q322 und Q265 in Abgang A.

Der Test umfasst 65 Leistungen, 32 Fehlerorte, drei Netzstärken und beide Grenzfälle mit der bisherigen Einstellung, da die Anpassung nur Q322 betrifft. Der Befehl `python -m pytest -q -s tests/test_sensitivity.py::test_reverse_pickup_on_feeder_b` gibt die Zeiten aus. Die Schwellen gelten ausschließlich für dreipolige Fehler in B, während Erdschlüsse und Rückspeisung im störungsfreien Betrieb getrennt ausgewertet werden.

## Beanspruchung der Betriebsmittel

Die [Berechnung](src/kurzschluss/duty.py) umfasst die 151 Parkleistungen der Hauptstudie. Bei dreipoligen Fehlern an den modellierten Knoten erreicht der symmetrische Schalterstrom sein Maximum an Q270 mit 6,101 kA. Für die überschlägige Prüfung des Ausschaltvermögens zählt der größere der beiden symmetrischen Phasenströme zu Beginn und im Dauerzustand.

Für den dreipoligen Stoßstrom wird zur Netzspitze √2 · κ · Iₙₑₜ der mit 300/175 multiplizierte Betrag der lokalen PV-Komponente addiert. Beide Spitzen werden konservativ als gleichzeitig angesetzt. Für die 20-kV-Sammelschiene gilt ein Fehler direkt an Knoten 39 mit einer angenommenen Abschaltzeit von 0,50 s.

Für die dreipolige thermische Beanspruchung wird das Quadrat des lokalen Effektivstroms bis zur netzseitigen Trennung abschnittsweise integriert. Hinzu kommt der abklingende Gleichanteil des Netzes gemäß der obigen Formel. Bei Kabel 60 zählt der Strom an Q322 bis zur Hauptabschaltung. Das Leiter-I²t erreicht höchstens 2,733 kA²s bei einem Vergleichswert von (17,39 kA)² · 1 s ≈ 302,4 kA²s. Bei Schaltgeräten bestimmen Kurzzeitstrom und Bezugsdauer der Vergleichsvariante das zulässige I²t. Die überschlägige Prüfung der thermischen Beanspruchung und die Kontrolle der Zeitgrenze erfolgen getrennt.

Die [Ergebnistabelle](results/tables/betriebsmittel.csv) enthält je Kriterium das Maximum über die geprüften Leistungen und relevanten Fehlerorte. Die Größen `ac` und `peak` sind in kA, `energy` in kA²s und `duration` in s angegeben. Die Angabe `within` bezieht sich jeweils auf ein einzelnes Kriterium.

## Grenzen und offene Punkte

- Niederohmige Erdung, Nullimpedanzen, Relaiswerte und Schalterzeiten sind Annahmen. Da beide Rechenwege dieselben Eingaben verwenden, bestätigen sie weder die tatsächliche Erdung noch die Wechselrichterregelung. Eine Spannungsregelung über Q(U) wurde nicht simuliert.
- Die symmetrische Lastflussrechnung erfasst weder Unsymmetrien noch Wandlerfehler. Nahe 350 A können Messabweichungen und Gerätetoleranzen die Anregung beeinflussen. Die Zeitgeber starten im Modell bei null. Eine vorherige Anregung durch Rückspeisung könnte die verfügbare Zeit verkürzen. Die Kennlinien und die Zeitreserve sind mit den tatsächlichen Relais und Wandlern zu prüfen.
- Der Einspeiseschutz an Knoten 39 und der lokale Niederspannungsschutz fehlen. Die Abschaltzeit an Knoten 39 lässt sich daher nicht aus der Staffelung ableiten. Bei einem Fehler zwischen Netzeinspeisung und Park trennt der Abgangsschalter nur die Netzseite. Ob der Park den Fehler weiter speist, hängt vom Anlagenschutz, der Entkupplungszeit und der Regelung nach dem Schalten ab. Ein Inselbetrieb wurde nicht simuliert.
- Bei einpoligen Fehlern beschränkt sich der Vergleich auf den symmetrischen Phasenstrom an den drei Schaltern. Stoßstrom und thermische Beanspruchung bleiben hier offen. Fehler an den Schalterklemmen, der Strom einschließlich Gleichanteil bei Kontakttrennung und die wiederkehrende Spannung wurden nicht untersucht. Ausgenommen sind auch zweipolige Fehler, Kabelschirm, Leiter-I²t bei Reserveabschaltung und Koordination mit Niederspannungssicherungen.
- Die Ergebnisse gelten für die geprüften Punkte. Sie belegen keine durchgehende Einhaltung zwischen den Punkten oder darüber hinaus. Die Studie liefert weder einen Normkonformitätsnachweis noch eine Freigabe für Anschluss, Betriebsmittel oder Schutzeinstellungen. Die Ausgabe [IEC 60909-0:2026](https://webstore.iec.ch/en/publication/68454) wurde nicht nachgerechnet.

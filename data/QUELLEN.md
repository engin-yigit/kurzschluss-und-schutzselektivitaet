# Eingangsdaten und Modellgrenzen

**Stand 13.12.2026** · Engin Yiğit

Die Parameter stehen in [study.toml](../config/study.toml). Es liegen keine Messwerte, Schutzprüfprotokolle oder Einstelldaten eines Netzbetreibers vor. Alle Grenzen in diesem Dokument sind Kriterien der Modellstudie.

## Referenznetz

Grundlage ist [MV Oberrhein in pandapower 3.3.0](https://pandapower.readthedocs.io/en/v3.3.0/networks/mv_oberrhein.html). Die Datei `mv_oberrhein_substations.json` stammt aus dem installierten Paket (BSD-3-Clause). Vor dem Einlesen werden Paketversion und SHA-256-Prüfsumme kontrolliert. Die Originaldatei wird nicht mitgeliefert. Die Nummern entsprechen den Indizes in der Datei.

| Teilnetz | Abgang A | Abgang B |
|---|---|---|
| Leitung am Knoten 39 / Leistungsschalter | 162 / 265 | 165 / 270 |
| Erster und entferntester 20-kV-Knoten | 80 und 190 | 86 und 223 |
| Ortsnetztransformator / 0,4-kV-Knoten | 10 / 14 | 48 / 262 |

Das Modell übernimmt die geschlossenen Leitungswege ab Knoten 39. Offene Verbindungen einschließlich ihrer Stichleitungen und Kapazitäten entfallen. Der vorgelagerte 110/20-kV-Transformator ist im Netzäquivalent enthalten. Im Hauptlauf hält der Lastfluss dessen 20-kV-Knoten bei 1,02 pu. Diese Annahme lässt Spielraum für den Spannungsfall bei hoher Last. Die Kurzschlussleistung wirkt nur im Fehlermodell.

Von 57 Ortsnetztransformatoren bleiben zwei mit je 0,63 MVA erhalten. Die übrigen 55 Lasten liegen mit unverändertem P und Q am jeweiligen Mittelspannungsknoten. Das Feld `original_bus` erhält die Zuordnung. Verluste und Spannungsfälle der entfallenen Transformatoren werden vernachlässigt. Die 60 vorhandenen Erzeuger werden vollständig entfernt. An Knoten 34 liegt ein einziger Ersatzpark. Auf Leitung 60 erhält der Lasttrennschalter 96 einen zusätzlichen, in Reihe liegenden Leistungsschalter 322 als Modellannahme. Die Zuordnung zum Leitungsende erfolgt über den Schalterknoten. Leitung 162 ist zum Einspeiseknoten hin orientiert.

## Betrieb und Suchbereich

- Die Lastfaktoren 0,1 und 0,6 folgen den zwei Lastzuständen des Referenznetzes. Die Einspeisung wird unabhängig davon variiert. Der Park speist im Lastfluss mit cos φ = 1 bei Nennleistung ein. Für diesen Betriebspunkt stimmen die Zahlenwerte in MW und MVA überein.
- Das symmetrische Lastflussmodell prüft 0,95 bis 1,05 pu in der Mittelspannung, 0,90 bis 1,10 pu in der Niederspannung und höchstens 100 % Auslastung laut Referenzdaten. Das engere Mittelspannungsband lässt Spielraum für nachgelagerte Spannungsfälle. Diese Filter ersetzen keine Anschlussprüfung.
- Der Bereich 0 bis 7,5 MVA umfasst den Basisfall 5 MVA sowie halbe und anderthalbfache Leistung. Der Suchlauf verfeinert jedes Intervall von 0,25 MVA auf 0,05 MVA und erfasst alle beobachteten Zustandswechsel. Eine Überschreitung der Betriebsgrenzen wird getrennt von einem Selektivitätsverlust ausgewiesen. Die Aussage gilt nur für die geprüften Punkte.
- Nach einer Vorprüfung wurde für den [Zusatzlauf](../METHODIK.md#zusatzlauf-bis-16-mva) ein separater Bereich bis 16 MVA gewählt, um die erwarteten Betriebsgrenzen bei beiden Spannungsannahmen zu erfassen. Die Schrittweite beträgt 0,25 MVA. 1,00 pu an Knoten 39 dient als Vergleich zum angenommenen Sollwert von 1,02 pu. Beide gelten nur im Lastfluss. Eine Blindleistungsregelung ist nicht modelliert.
- Die 25 % Lastreserve und die Phasenanregung werden getrennt geprüft. Bei Q265 entsprechen sie 280 und 350 A, bei Q270 240 und 300 A und bei Q322 160 und 200 A. Die ungerichtete Anregung an Q265 wird bei konstanter Rückspeisung mit anfangs leerem Zeitgeber ausgewertet.

## Ergänzte Kurzschlussdaten

Sämtliche folgenden Werte sind Annahmen, soweit keine andere Quelle genannt ist. Die Annahmen wurden vor der Kurzschlussrechnung festgelegt.

| Größe | Ansatz und Begründung |
|---|---|
| [Netzäquivalent](https://pandapower.readthedocs.io/en/v3.3.0/elements/ext_grid.html) | 120 und 180 MVA mit R/X = 0,1 für eine überwiegend induktive Einspeisung. Der 25-MVA-Transformator mit 11,2 % Kurzschlussspannung liefert als Größenvergleich 25 / 0,112 ≈ 223 MVA bei idealer Einspeisung ohne Korrekturfaktoren. Beide Ansätze bleiben auch bei ±20 % darunter. |
| Sternpunkt | Synthetisches niederohmig geerdetes Netz mit X₀/X₁ = 1 und R₀/X₀ = 3 am Knoten 39. Die erhöhte Resistanz bildet einen resistiven Rückweg im Ersatznetz ab. Es gibt keinen gesicherten Erdungsbefund für Oberrhein. Die Ergebnisse sind nicht auf kompensierte oder isolierte Netze übertragbar. |
| Kabel | R₀/R₁ = 4, X₀/X₁ = 2 und C₀/C₁ = 1 als vereinfachter Rückweg über Schirme und Erde. Gleiche Kapazitäten unterstellen einzeln geschirmte Adern. 250 °C ist die Kurzschluss-Grenztemperatur für [NA2XS2Y, 12/20 kV](https://klz-cables.com/de/products/na2xs2y/na2xs2y). Ihre Verwendung als Endtemperatur für den Minimalfall ist eine obere Temperaturannahme. |
| Freileitung | R₀/R₁ = 2,5, X₀/X₁ = 3 und C₀/C₁ = 0,6 bilden einen längeren, induktiven Erdrückweg ab. 150 °C dient als angenommener heißer Zustand für den Minimalfall. Leitergeometrie, Bodenwiderstand und tatsächliche Endtemperaturen sind unbekannt. |
| [Transformatoren](https://pandapower.readthedocs.io/en/v3.3.0/elements/trafo.html) | Dyn5 aus der Typbibliothek, im Modell Dyn mit 150° und neutraler Stufe. Direkte Sternpunkterdung auf der Unterspannungsseite. Die Dreieckwicklung sperrt den Übergang des Nullsystems ins Mittelspannungsnetz. Als Ausgangswert gelten gleiche Kurzschlussimpedanzen im Null- und Mitsystem, symmetrische Aufteilung der Streuimpedanz, hochohmiger rein induktiver Magnetisierungszweig (mag0_percent = 100, mag0_rx = 0). |
| Unsicherheit | Netz-, Leitungs- und Transformator-Nullimpedanz getrennt um ±30 % skalieren, zusätzlich alle drei gemeinsam. Die neun Varianten halten Impedanzwinkel, Kapazitäten und Mitsystem fest. Der Bereich ist ein Belastungstest der Annahmen und kein statistisches Vertrauensintervall. |

## Kurzschlussbeitrag des Parks

[SMA, Iscpv-TI-de-22, S. 4 und 7](https://files.sma.de/downloads/Iscpv-TI-de-22.pdf) nennt für STP 110-60 im Modus „full“ 175 A Anfangsstrom und 158,8 A Dauerstrom bei 158,8 A Maximalstrom. Daraus folgt als vereinfachter Skalenfaktor für den Park 175 / 158,8 ≈ 1,102. Dabei wird der Maximalstrom als Bezugsstrom angesetzt. Die Übertragung auf die 20-kV-Seite vernachlässigt das interne Parknetz. Der Anfangswert gilt höchstens 50 ms. Die Schutzbewertung muss den länger anstehenden Strom getrennt behandeln.

[Das Ersatzspannungsquellenverfahren](https://pandapower.readthedocs.io/en/v3.3.0/shortcircuit/currents.html) in der verwendeten Version berücksichtigt bei `case="min"` keinen Umrichterstrom aus `sgen`. Ein schwaches Netz mit aktiver PV-Einspeisung braucht daher eine gesonderte Auswertung. Das [Zeigermodell](../METHODIK.md#zeigermodell-für-die-schutzorte) berechnet die Zweigströme einschließlich des Erdrückwegs separat.

## Schutz und Betriebsmittel

Die folgenden Angaben dienen als Vergleichsdaten für die 20-kV-Ebene. Die tatsächliche Bestückung der Stationen ist unbekannt. Die Produktseiten dienen als Einstieg in die Herstellerbibliothek. Die genauen Dokumentkennungen sind angegeben, da die direkten Download-Links von ABB zeitlich begrenzt sein können.

| Prüfobjekt | Vergleichswert und Beleg |
|---|---|
| Schalter 265, 270 und 322 | [ABB VD4](https://new.abb.com/medium-voltage/de/mittelspannungsprodukte/leistungsschalter), Dokument `MA_VD4-40KA(EN)P_647654011-0907y.pdf`, Tabelle VD4 für UniGear ZS1, 24 kV, S. 24. Gewählte Variante mit 16 kA symmetrischem Ausschaltstrom, 16 kA für 3 s und 40 kA Einschaltstrom. |
| Sammelschiene 39 | [ABB UniGear ZS1](https://www.abb.com/global/en/areas/electrification/medium-voltage/switchgear/air-insulated/unigear/zs1), Handbuch 1VLM000363 Rev. P, Abschnitt 2.3, Spalte 24 kV der Standardanlage. Modellannahme am oberen Ende der Baureihe mit 31,5 kA für 3 s und 80 kA Stoßstrom. |
| Leiter der Leitung 60 | [BAYKA, NA2XS2Y, 12/20 kV](https://www.bayka.de/productDocs/Produktinformation_EN.132927049.pdf), Bestellnummer 4752300, S. 1–2. 185 mm² Al, 25 mm² Schirm, 17,39 kA für 1 s, maximal 5 s. Das Datenblatt liefert die Leitergrenze. Die Netzimpedanz bleibt die des Referenznetzes. Als Gegenprobe ergibt [k = 94 für Aluminium mit XLPE](https://www.electrical-installation.org/enwiki/Verification_of_the_withstand_capabilities_of_cables_under_short-circuit_conditions) bei 185 mm² ebenfalls 17,39 kA für 1 s. |
| PV-Stromspitze | [SMA Iscpv-TI-de-22](https://files.sma.de/downloads/Iscpv-TI-de-22.pdf), S. 4 und 7, STP 110-60. Spitzenwert 300 A bezogen auf 158,8 A. Die Skalierung auf einen Ersatzpark und die gleichzeitige Überlagerung mit der Netzspitze sind Annahmen. |

Der [ABB REF601, Abschnitt 4.7](https://library.e.abb.com/public/b22ec718635f225cc1257b130056cc6a/REF601_IEC_UM_1MDU07204-YN_ENc.pdf#page=32) liefert die Konstanten der normal inversen Kennlinie. [IEC 60255-151](https://webstore.iec.ch/en/publication/1166) beschreibt den fachlichen Rahmen. Das [ABB Distribution Automation Handbook, Abschnitt 8.2](https://library.e.abb.com/public/eccfd9ab4d23ca1dc125795f0042c8db/DAHandbook_Section_08p02_Relay_Coordination_757285_ENa.pdf) erläutert den Einfluss von Schalterzeit, Mess- und Zeitfehlern auf die Staffelung. Für die Modellstudie wurden die Zeitreserve, Schalterzeit, Ansprechwerte, Begrenzung der Kennlinie und Zeitmultiplikatoren separat festgelegt. Die Abschaltzeit von 0,50 s für die Schiene 39 ist eine eigenständige Annahme für den thermischen Vergleich. Der Einspeiseschutz fehlt im Modell. Eine konkrete Gerätekonfiguration wird damit nicht nachgebildet.

## Reproduktion der Eingangsprüfung

Unter CPython 3.13.9 in einer isolierten Umgebung mit den Paketen aus `requirements-dev.txt` im Projektverzeichnis `python -m pytest -q -s` ausführen. Der Lastflusstest durchläuft 62 Betriebspunkte und kontrolliert die Wirkleistungsbilanz mit 10⁻⁶ MW absoluter Toleranz. Die Winkelinitialisierung berücksichtigt die Schaltgruppe der Transformatoren. Die vollständige [Reproduktion](../METHODIK.md) prüft die Betriebsgrenzen an 302 Punkten des verfeinerten Rasters und an 260 Punkten des Zusatzlaufs.

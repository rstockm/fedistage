# Finden, lesen und zitieren

## Purpose

Sam findet einen Begriff und kann anderen genau die betreffende Folie zeigen.

## ADDED Requirements

### Requirement: Lesbare und zitierbare Folien

**MUST** – Volltextsuche, Folien und Lesetext sind ohne Anmeldung erreichbar. Die Suche findet die aktuelle Fassung. Der dunkle Player zeigt Bild, Position, Fassung, Navigation und Teilfunktion auf Deutsch und Englisch. Folienfarben bleiben erhalten. Jede Folie liefert im ersten HTML einen festen Link und eine eigene Open-Graph-Karte mit vollständigem Bild und Alternativtext.

#### Scenario: Fundstelle wiederfinden

- **WHEN** Sam „Polarlicht“ sucht, die Adresse teilt und Lea eine korrigierte Fassung veröffentlicht
- **THEN** öffnet die erneute Suche v2/18. Der geteilte Link zeigt weiterhin v1/17 mit deren Lesetext und Bild.

#### Scenario: Bild und Bedienung

- **WHEN** Sam auf dem Telefon oder per Tastatur am Desktop von Folie 16 zu 17 blättert und den Link kopiert
- **THEN** stimmen Bild, Nummer und Adresse überein. Beide Adressen liefern auch ohne Skripte unterschiedliche, zur jeweiligen Folie passende PNG-Vorschauen.

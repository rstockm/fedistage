# Vorträge und Fassungen

## Purpose

Eine Person kann mehrere Vorträge verwalten und eine Korrektur veröffentlichen, ohne alte Zitate zu verschieben.

## ADDED Requirements

### Requirement: Bewusste Freigabe und Rückzug

**MUST** – Nur das berechtigte Konto darf seinen Entwurf freigeben, korrigieren oder zurückziehen. „Meine Vorträge“ zeigt auch Entwürfe. Profil und Suche enthalten ausschließlich freigegebene Vorträge. Eine persönliche Ankündigung im Fediverse erfordert eine eigene Entscheidung.

#### Scenario: Erster und zweiter Vortrag

- **WHEN** Lea nach der privaten Vorschau Titel, Sprache und Veröffentlichungsrechte bestätigt und später einen weiteren Vortrag veröffentlicht
- **THEN** sieht das Publikum zwei getrennte Hauptadressen. Ein privater Entwurf ist auch per Direktlink für Dritte unzugänglich. Das Hochladen erzeugt keinen persönlichen Post.

#### Scenario: Korrektur

- **WHEN** Lea eine neue Fassung mit einer zusätzlichen Seite vor Folie 17 freigibt
- **THEN** öffnet die Hauptadresse v2. Fassung 1, Folie 17 und ihre Gesprächszuordnung bleiben unverändert.

#### Scenario: Rückzug

- **WHEN** Lea den Vortrag zurückzieht
- **THEN** verschwinden Profil- und Suchtreffer. Die bisherigen öffentlichen Adressen einschließlich Bildern liefern `410`. Die Oberfläche weist auf die separat verwalteten Beiträge im Fediverse hin.

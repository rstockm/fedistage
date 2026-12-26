# ADR-0005: Ein Vortrag, feste Fassungen, eine Webseite pro Folie

- Status: Proposed
- Datum: 2026-12-20
- Verantwortlich: Publikation und Player
- Betroffene Guideline: GUIDELINES.md §§4–6, 8; DATA-GUIDELINES.md §§2, 5
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

Der Vortragende korrigiert einen Fehler. Die Konferenz will stets die aktuelle Fassung zeigen, eine Leserin die damals gezeigte Folie zitieren. Suchmaschinen und Fediverse-Clients rufen häufig nur das HTML ab.

## Entscheidung

Die Hauptadresse `/p/{id}/` zeigt die aktuelle veröffentlichte Fassung. `/p/{id}/v/{n}/` und `/p/{id}/v/{n}/s/{k}/` adressieren eine konkrete Veröffentlichung und deren Folie ab 1. IDs sind zufällige UUIDs; vergebene Nummern werden nie neu belegt. Titel, Dateiname und Marke sind kein Teil des Schlüssels.

Bei Freigabe werden Reihenfolge, Dateien, Text einschließlich manueller Korrekturen und bibliografische Angaben festgeschrieben. Eine Korrektur erzeugt eine neue Fassung. Nachträglich hinzugefügte Aufzeichnung, Materiallinks und die Diskussion gehören zum Vortrag. Folienkommentare behalten zusätzlich ihre genaue Fundstelle.

Jede Folie liefert serverseitig ein responsives Bild, Text, Navigation und eigene Metadaten. Eine Linkkarte zeigt die konkrete Folie. Archivfassungen bleiben bis zum Rückzug erreichbar, die Suche verwendet den aktuellen Stand. Zurückgezogene Adressen antworten ohne Nutzinhalt mit `410`.

[Prüfung von Cards und Mastodon](../fediverse-praxis.md): Das serverseitige Muster mit eigener PNG (1.200 × 630), `canonical`, `og:url`, `og:image` und Bildbeschreibung lässt sich direkt in die Folienseite integrieren. Vor Wiederverwendung revalidieren. Wer als Vortragende eine Folie gezielt [als Bild postet](0010-gespraech.md), fügt dem Beitrag das Bild mit Alternativtext und fester Webadresse bei.

## Alternativen

Ein PDF mit `#page=17` bietet keinen eigenen HTTP-Abruf für die Vorschau. Ein Browser-PDF-Player als einziger Weg erschwert Mobilansicht, Suche und semantischen Text. Eine Adressierung nur nach Foliennummer verschiebt Zitate bei jeder Einfügung.

## Konsequenzen

Vorschauen und Fassungen erhöhen das Datenvolumen. Rückzug betrifft auch Bild, Linkkarte und Suchindex. Über den eigenen Heimdienst gepostete Bilder und fremde Kopien können weiterhin erreichbar sein.

## Verifikation

Der [Kongresstest](../projektplan.md) prüft den Wechsel von Folie 17 auf 18, Direktaufruf ohne JavaScript, Vorschautext, HTTP-Status nach Rückzug und Links auf zwei getrennten Domains.

## Ablösung

Eine Änderung am öffentlichen URL-Vertrag benötigt vorab einen Kompatibilitäts- und Migrationsnachweis für bestehende Zitate.

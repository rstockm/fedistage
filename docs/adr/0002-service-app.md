# ADR-0002: Eine Django-Service-App je Installation

- Status: Proposed
- Datum: 2026-12-20
- Verantwortlich: Anwendungsentwicklung
- Betroffene Guideline: GUIDELINES.md §§3.2, 4–6, 9; DATA-GUIDELINES.md §§1–2
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

Die Anwendung braucht serverseitige Berechtigungen, vollständig lesbare Seiten für Suchmaschinen und gemeinsam bearbeitbare Veröffentlichungen. Neue Mitwirkende sollen mit einem überschaubaren Werkzeugbestand lokal starten können.

## Entscheidung

- Profil **Service App**. Python ab 3.13, `uv`, Django 5.2 LTS, Gunicorn, Pillow und WhiteNoise für statische App-Assets. Patchstände stehen in `uv.lock`. WhiteNoise liefert keine Uploads aus.
- Django Templates liefern vollständige Seiten, dazu eigenes CSS und wenig Vanilla-JavaScript. **Kein HTMX, Tailwind oder Node:** Die wenigen dynamischen Stellen (Importstatus, Gespräch, Tasten, Wischen, Link kopieren) kommen ohne Framework und ohne Build-Schritt aus. Keine Drittanbieter-CDNs.
- Der Player reagiert direkt im Browser. Die Folienadresse beschreibt die bestätigte Auswahl.
- Django ORM und Migrationen führen den operativen Zustand in SQLite. Eindeutigkeit und Bereichsprüfungen in der Datenbank, kurze Transaktionen, bedingte Updates mit Revisionsnummer. Ein Konflikt liefert `409` mit Möglichkeit zum Neuladen. Kein Verlass auf Zeilensperren.
- SQLite FTS5 hält einen wiederaufbaubaren lokalen Suchindex. Nur diese virtuelle Tabelle und ihre Abfragen benötigen gekapseltes, parametrisiertes SQL. Build und Start prüfen die FTS5-Unterstützung.
- Zwei synchrone Web-Worker als Ausgangswert und ein getrennter serieller [Import](0004-dokumentimport.md). Die Heimdienste übernehmen die Föderation. Der Player liest das [Gespräch](0010-gespraech.md) und die [Reaktionen](0007-statistik.md) über deren API.

## Alternativen

Eine statische App kann die kontenübergreifenden Rechte nicht selbst durchsetzen. Eine SPA mit separater API, ein externer Suchcluster oder eine zweite operative Datenbank erhöhen den Betriebsaufwand. Eine eigene Animationsbibliothek prüfen wir erst, wenn ein konkreter Versuch mit Browsermitteln zu aufwendig wird.

## Konsequenzen

Lesen und Navigation funktionieren auch bei fehlendem Clientskript. Der Schreibdurchsatz einer einzelnen SQLite-Datenbank ist begrenzt. Suche kennt zunächst Unicode-Wortgrenzen, keine sprachspezifische Morphologie. Die Versionswahl wird vor dem ersten Build auf Supportzeitraum und Sicherheitsupdates geprüft.

## Verifikation

Auf Telefon und Desktop den Player während eines Imports lesen und eine Folie suchen. Vor dem [öffentlichen Pilot](../betrieb.md) Ressourcen, gleichzeitige Schreibzugriffe und Wiederherstellung des Index prüfen.

## Ablösung

Wiederholte Schreibkonflikte im Normalbetrieb, nicht erreichte Antwortzeiten nach Messung oder ein echter externer Client lösen eine erneute Architekturprüfung aus.

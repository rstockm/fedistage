# ADR-0006: Direkt im Player mit dem Heimkonto handeln

- Status: Proposed
- Datum: 2026-12-20
- Verantwortlich: Community und Sicherheit
- Betroffene Guideline: GUIDELINES.md §§2, 6.3, 11; OPERATIONS-GUIDELINES.md §§1, 3
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

Sam möchte ein Herz setzen oder eine Frage stellen. Eine Registrierung und wiederholte Wechsel zum Heimdienst unterbrechen den Vortrag.

## Entscheidung

Die gewählte Aktion startet direkt die passende Autorisierung mit [Kontoprüfung](0003-fediverse-anmeldung.md). Eine aktive Berechtigung gilt für weitere gleichartige Aktionen. Keine pauschalen Schreibrechte. Das Konto, der endgültige Inhalt und das Ziel sind vor dem Absenden sichtbar.

| Aktion auf Mastodon | Zusätzlich benötigtes Recht |
|---|---|
| Fremden Zielbeitrag auf dem eigenen Server auflösen | `read:search` |
| Favorisieren und zurücknehmen | `write:favourites` |
| Ankündigen, boosten, Boost zurücknehmen, antworten | `write:statuses` (erlaubt auch das Ändern und Löschen eigener Beiträge) |
| Als Vortragende ein Folienbild hochladen | `write:media` zusätzlich zum Posten |

Die [Status-API](https://docs.joinmastodon.org/methods/statuses/) erwartet eine lokale Ziel-ID des handelnden Heimservers. Nach [Auflösung der URI](https://docs.joinmastodon.org/methods/search/#v2) Urheber und Ziel prüfen. Den direkten Vorgänger und die öffentliche Sichtbarkeit vor dem Senden festlegen. Zustandsänderungen nur per bewusstem, CSRF-geschütztem POST. Ein Login versendet nichts.

Rückkehr zur Folie und zum Entwurf im selben Tab. Beim Kontowechsel keine fremden Eingaben übernehmen. Aktionsrechte nur kurzzeitig serverseitig geschützt halten, als Startwert höchstens eine Stunde. Keine Tokens in Browserdaten, Backups oder Logs. Trennen und Abmelden beenden den lokalen Zugriff, Token soweit möglich widerrufen.

## Alternativen

Ohne Schreibrecht den Link zum Original anbieten. Ein geöffnetes Fenster ist kein Beleg für eine ausgeführte Aktion.

## Konsequenzen

Eine neue Berechtigung kann eine Zustimmung erfordern. Mit aktiver Freigabe reicht ein Klick. Es gibt keine lokale Ersatzreaktion.

## Verifikation

Like und Rücknahme am Vortrag, eine echte Antwort an Sam sowie Abbruch ohne Versand oder Kontoanlage prüfen.

## Ablösung

Engere Rechte oder einen kürzeren Weg übernehmen, sobald er am Zielserver nachweislich funktioniert.

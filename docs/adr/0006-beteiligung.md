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

Die gewählte Aktion startet direkt die passende Autorisierung mit [Kontoprüfung](0003-fediverse-anmeldung.md). Gefällt mir, Boost und Antwort werden in einer gemeinsamen Zustimmung erfragt (`read:search`, `write:favourites`, `write:statuses`), das Bildrecht erst beim Folienbild. Die reine Anmeldung bleibt beim Profilrecht. Das Konto, der endgültige Inhalt und das Ziel sind vor dem Absenden sichtbar.

| Aktion auf Mastodon | Zusätzlich benötigtes Recht |
|---|---|
| Fremden Zielbeitrag auf dem eigenen Server auflösen | `read:search` |
| Favorisieren und zurücknehmen | `write:favourites` |
| Ankündigen, boosten, Boost zurücknehmen, antworten | `write:statuses` (erlaubt auch das Ändern und Löschen eigener Beiträge) |
| Als Vortragende ein Folienbild hochladen | `write:media` zusätzlich zum Posten |

Die [Status-API](https://docs.joinmastodon.org/methods/statuses/) erwartet eine lokale Ziel-ID des handelnden Heimservers. Nach [Auflösung der URI](https://docs.joinmastodon.org/methods/search/#v2) Urheber und Ziel prüfen. Den direkten Vorgänger und die öffentliche Sichtbarkeit vor dem Senden festlegen. Zustandsänderungen nur per bewusstem, CSRF-geschütztem POST. Ein Login versendet nichts.

Rückkehr zur Folie und zum Entwurf im selben Tab. Beim Kontowechsel keine fremden Eingaben übernehmen. Anmeldung und Aktionsrechte gelten bis zur ausdrücklichen Abmeldung, auch nach längst geschlossenem Browser. Technische Grenze: Browser behalten Cookies höchstens 400 Tage; jeder Nutzungstag beginnt die Frist für Sitzung und Token neu. Tokens nur serverseitig geschützt und flüchtig halten: Nach Neustart oder Deployment kann eine neue Zustimmung nötig sein. Keine Tokens in Browserdaten, Backups oder Logs. Trennen und Abmelden beenden den lokalen Zugriff; abgemeldete, ersetzte und abgelaufene Token soweit möglich widerrufen (abgelaufene beim nächsten Speichern eines Tokens). Lehnt der Heimserver ein Token ab, wird es verworfen und die Zustimmung neu erfragt.

Preis dieser Entscheidung: Schreib-Tokens liegen lange auf dem Server, bei einem Einbruch ist der mögliche Schaden größer, und die erste Zustimmung umfasst mehr als die gewählte Aktion. Verworfen: eine Stunde ab Erstellung (ständige Rückfragen) und 7 Tage ab letzter Nutzung ([Issue #9](https://github.com/rstockm/fedistage/issues/9)).

## Alternativen

Ohne Schreibrecht den Link zum Original anbieten. Ein geöffnetes Fenster ist kein Beleg für eine ausgeführte Aktion.

## Konsequenzen

Eine neue Berechtigung kann eine Zustimmung erfordern. Mit aktiver Freigabe reicht ein Klick. Es gibt keine lokale Ersatzreaktion.

## Verifikation

Like und Rücknahme am Vortrag, eine echte Antwort an Sam sowie Abbruch ohne Versand oder Kontoanlage prüfen.

## Ablösung

Engere Rechte oder einen kürzeren Weg übernehmen, sobald er am Zielserver nachweislich funktioniert.

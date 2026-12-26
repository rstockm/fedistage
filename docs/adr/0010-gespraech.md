# ADR-0010: Den Vortragsbeitrag auf dem Heimserver nutzen

- Status: Proposed
- Datum: 2026-12-20
- Verantwortlich: Föderation und Produkt
- Betroffene Guideline: GUIDELINES.md §§2, 6.3, 8, 11; OPERATIONS-GUIDELINES.md §§1, 3
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

Eine Linkkarte zeigt ein Bild. Für eine Unterhaltung über Dienstgrenzen brauchen Sam und Lea außerdem einen Beitrag, auf den beide antworten können.

## Entscheidung

Für den ersten Versuch nutzen wir den vorhandenen Heimserver der vortragenden Person. Er übernimmt ActivityPub, Zustellung und die öffentliche Ansicht des Gesprächs. Die [Mastodon-API](../fediverse-praxis.md) ist der erste Prüfweg.

| Gegenstand | Zuordnung |
|---|---|
| Vortrag | Lea kündigt ihn bewusst über ihr Konto an. Der Beitrag mit der Hauptadresse bleibt bei einer Korrektur derselbe. Er ist das Ziel für Likes und Boosts. |
| Folie | Jede Folie hat eine eigene [Webseite mit Bildkarte](0005-folienadressen.md). Wenn Lea eine Folie als Bild postet, speichert FediStage die URI dieser Bildantwort beim festen Folienzitat. |
| Frage | Eine öffentliche Antwort auf den Bildbeitrag gehört zur Folie. Fehlt der Bildbeitrag, antwortet der Player auf die Ankündigung mit Folienlink und speichert die Zuordnung der Frage. |
| Folgeantwort | Sie antwortet auf den direkten Vorgänger und übernimmt dessen Folienbezug. Das Antwortfeld füllt die `@`-Erwähnungen (beantwortete Person, Vortragende) sichtbar und änderbar vor. Die Darstellung verlinkt auf das jeweilige Original. |

Beim Öffnen und nach Aktionen den öffentlichen Hauptbeitrag und `GET /api/v1/statuses/:id/context` auf seinem Server lesen. Aus `descendants` mit `in_reply_to_id` den Baum bilden. Lokale IDs gelten nur auf diesem Server. Für [Aktionen auf anderen Servern](0006-beteiligung.md) die globale `uri` auflösen. Nur öffentliche, zuordenbare Beiträge und ihre [Reaktionen](0007-statistik.md) darstellen.

## Alternativen

Ein eigener Dienstakteur mit Inbox, Outbox und Zustellprozess wäre eine Option, falls der Heimserver die Kernaufgabe nachweislich nicht erfüllt. Eine zweite lokale Diskussion würde das Gespräch aufteilen.

## Konsequenzen

Ohne Leas Ankündigung bleiben Weblinks und Bildkarten verfügbar. Der Gesprächsverlauf hängt von ihrem Server und seinen Abrufgrenzen ab. Bei fremden Instanzen können Antworten fehlen. Mit Rückzug sperrt FediStage die lokalen Inhalte. Die Person behält die Kontrolle über ihre bereits geposteten Beiträge und Bilder beim Heimdienst.

## Verifikation

Mit Freigabe auf zwei unabhängigen Servern die [vier Testbeiträge](../ux/fediverse.md) vergleichen. Im Player müssen Frage, direkte Antwort, Rückfrage und zweite direkte Antwort samt verfügbaren Reaktionen mit den Originalen übereinstimmen.

## Ablösung

Falls diese Probe selbst nach Aktualisierung einen falschen oder unvollständigen Verlauf zeigt, den fehlenden Schritt untersuchen und das Modell vor der Abnahme neu bewerten.

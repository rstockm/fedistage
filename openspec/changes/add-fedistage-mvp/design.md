# Design

## Context

Der MVP soll die [Geschichte um Folie 17](../../../docs/ux/fediverse.md) mit einem echten Gespräch belegen. Es gibt bisher ein lokales Klickmodell und keine Bestandsdaten. Die technischen Entscheidungen sind Vorschläge.

## Goals / Non-Goals

Eine selbst betreibbare Web-App, ein bestehendes Fediverse-Konto pro Person und ein öffentlicher Gesprächsverlauf pro Vortrag. Für den ersten Versuch nutzen wir die vorhandene Mastodon-API. Eigene Inbox, Outbox, Signaturschlüssel, Zustellaufträge und ein separater Föderationsprozess entfallen.

## Decisions

### Ein vorhandenes Gespräch anzeigen

1. Lea veröffentlicht die Folien lokal. Erst auf **Im Fediverse ankündigen** und nach ausdrücklicher Zustimmung sendet ihr Heimdienst den öffentlichen Hauptbeitrag mit der dauerhaften Vortragsadresse. FediStage speichert dessen Server, lokale Status-ID, globale URI und Webadresse beim Vortrag.
2. **Als Bild posten** sendet für eine von Lea gewählte Folie das gerenderte Bild mit Alternativtext und Festlink als direkte Antwort. Die Zuordnung zur konkreten Fassung und Folie bleibt erhalten. Bei erneutem Öffnen zeigt FediStage den vorhandenen Beitrag.
3. Der Player lädt den öffentlichen Hauptbeitrag und dessen `context` beim Ursprungsserver. `in_reply_to_id` bestimmt dort die Eltern, `uri` identifiziert das Original über Servergrenzen hinweg. Der Bildbeitrag ordnet den gesamten Zweig der Folie zu. Eine erste Frage im Player ohne Bildbeitrag antwortet auf den Hauptbeitrag mit festem Folienlink. Die App merkt sich dafür die bestätigte Beitrags-URI und die Folie. Unverbundene Linkposts bleiben außen vor.
4. Nur `public` mit belegtem Bezug anzeigen. Fremden Text sicher rendern, Inhaltswarnungen beachten und zum Original verlinken. Beim Öffnen und nach Aktionen neu laden. Likes und Boosts vom Hauptbeitrag übernehmen, die der Kommentare beim jeweiligen Kommentarserver abfragen, sichtbare menschliche Antworten im Baum zählen. Keine lokalen Kopien von Kommentartexten oder eigene Reaktionslisten.
5. Für direkte Aktionen die Ziel-URI beim Heimdienst der handelnden Person auflösen, Urheber und URI prüfen und dessen lokale ID verwenden. Antworten richten sich an den direkten Vorgänger. Bei ausbleibender Bestätigung keinen Erfolg vortäuschen. Die Folien funktionieren unabhängig vom Abruf des Gesprächs.

[Gespräch und Grenzen](../../../docs/adr/0010-gespraech.md) · [Aktionsrechte](../../../docs/adr/0006-beteiligung.md) · [Zählung](../../../docs/adr/0007-statistik.md)

### Eine Installation

- [Django mit Templates und SQLite](../../../docs/adr/0002-service-app.md). Ein Webdienst und ein [serieller, isolierter Import](../../../docs/adr/0004-dokumentimport.md). Original, PDF, Folienbilder und Karten liegen geschützt in [`STATE_DIR/files/`](../../../docs/adr/0009-lokale-dateien.md). Keine direkte Dateifreigabe durch den Proxy.
- Ein Konto besitzt mehrere Vorträge, jeder Vortrag mehrere feste Fassungen, jede Fassung eine geordnete Liste von Folien. Die Freigabe schaltet die vollständige Fassung, das Profil und den FTS5-Index gemeinsam um. Ein Rückzug sperrt alle lokalen Ausgaben einschließlich Karten. Externe Beiträge verwaltet die Person bei ihrem Dienst.
- [Feste URLs](../../../docs/adr/0005-folienadressen.md): `/p/{id}/` für den aktuellen Vortrag, `/p/{id}/v/{n}/` für eine Fassung, `/p/{id}/v/{n}/s/{k}/` für die Folie. Jede HTML-Antwort enthält Text, Navigation und Open Graph samt absoluter Bildadresse. Die PNG zeigt die ganze Folie eingepasst in 1.200 × 630 Pixel.
- Ein Materialvorschlag speichert Absender, Vortrag, optional Folie, HTTPS-Link und Entscheidung. Das Ziel bleibt bis zur Annahme privat. Die vortragende Person prüft das Original selbst. PeerTube-Zeitangaben im Link erhalten. Keine Vorschauabrufe, Medienkopien oder externen Player.
- Durchgehend dunkle, responsive Oberfläche auf Deutsch und Englisch mit Originalfarben der Folien, semantischem HTML, sichtbarem Fokus und erreichbaren Aktionen ab 320 CSS-Pixeln.

### Rechte

[OAuth mit PKCE](../../../docs/adr/0003-fediverse-anmeldung.md) für den ersten kompatiblen Dienst. Ein Kontofeld, gebundene Rückkehr, Identität prüfen. Schreibrechte erst für die gewählte Aktion, kurzzeitig serverseitig, trennbar. Nur die Vortragsverwaltung braucht ein lokales Konto. Kein automatischer Post beim Login, Upload oder Öffnen einer URL.

HTTPS, sichere Sitzung, CSRF- und Objektprüfung für Änderungen. Nur geprüfte öffentliche Netzziele für Serverabrufe, begrenzte Antworten und Laufzeiten. Keine Tokens, privaten Texte oder Suchanfragen in Logs. Keine Ausführung fremder Dokumente ohne Isolation.

## Risks / Trade-offs

Der Heimserver kann öffentliche Antworten oder Reaktionen übersehen. Deshalb vor weiterer Umsetzung einen realen Zweig über zwei Server prüfen. Die [Praxisprüfung](../../../docs/fediverse-praxis.md) dokumentiert API-Grenzen. Eine reine Linkkarte ist vom Client abhängig. Ohne Unterstützung für direkte Aktionen bleibt der Weg zum Original.

## Migration Plan

Leere Installation mit synthetischen Beispielen und kontrollierten Gegenstellen. [Gemeinsame Quelle](../../../docs/adr/0001-verteilung.md) und [Betriebswege](../../../docs/adr/0008-betriebswege.md) bleiben erhalten. Öffentliche Installation, Release und Datenübernahme gehören zum späteren Pilot.

## Open Questions

Liefert der Heimserver die vollständige Beispielunterhaltung einschließlich einer verschachtelten Antwort und ihrer Reaktionen? Wie viele Zustimmungen brauchen Lea und Sam tatsächlich?

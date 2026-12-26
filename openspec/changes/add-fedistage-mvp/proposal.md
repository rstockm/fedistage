# Proposal

## Why

Sam stellt in der eigenen App eine Frage zu Folie 17. Lea antwortet im Player und verlinkt auf 12:43 in PeerTube. Jo bietet ein Foto von Pixelfed an. Damit zeigt [eine einzige Geschichte](../../../docs/ux/fediverse.md), wie freie Dienste mit vorhandenen Konten zusammenarbeiten können.

## What Changes

- Ein Einstieg mit bestehendem Konto, lokale Dateien, private Vorschau und feste Folienlinks mit Bildkarte.
- Der öffentliche Vortragsbeitrag der vortragenden Person verbindet beide Ansichten des Gesprächs. Likes und Boosts gelten der Präsentation. Ein gezielt geteilter Bildbeitrag verbindet Antworten mit der Folie.
- Ein privater Vorschlag enthält einen Link. Die vortragende Person entscheidet über die Verknüpfung.

### Non-Goals

Eigener ActivityPub-Server, parallele lokale Diskussion, weitere Anmeldeverfahren, Nextcloud, Medienhosting, Detailstatistik und Betriebsautomatisierung. Der öffentliche Pilot braucht eine gesonderte Freigabe.

## Capabilities

### New Capabilities

- `fediverse-login`: bestehendes Konto bestätigen und zur Aufgabe zurückkehren.
- `document-import`: PDF, PPTX und ODP lokal und privat aufbereiten.
- `publication`: Vorträge, Freigabe, Fassungen und Rückzug verwalten.
- `slide-player`: finden, lesen und mit Bildvorschau zitieren.
- `federated-conversation`: mit dem Heimkonto auf den Vortrag reagieren und auf beiden Seiten antworten.
- `material-offers`: einen Link privat vorschlagen, annehmen oder entfernen.
- `service-operations`: die Vorführung aus demselben Quellstand unabhängig starten und prüfen.

### Modified Capabilities

Keine. Das Projekt ist in Planung.

## Impact

Für den ersten Versuch verwenden wir die [vorhandene Schnittstelle des Heimdienstes](../../../docs/fediverse-praxis.md). Ihr öffentlicher Verlauf kann begrenzt sein. Der Test über zwei Server steht daher am Anfang. [Entwurf](design.md) · [Umfang und spätere Schritte](../../../docs/projektplan.md)

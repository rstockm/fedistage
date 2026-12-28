# FediStage · Ein Vortrag, viele Dienste, ein Gespräch

> „Dieser Dienst soll erstmalig zeigen, wie das Fediverse zusammenarbeiten könnte wenn sich alle mal anstrengen würden.“

**MVP-Entwurf · 20. Dezember 2026.** Eine selbst betreibbare Alternative zu SlideShare ist unser Beispiel dafür. Wir wollen sehen, wie weit wir mit einem echten Vortrag, vorhandenen Konten und den Schnittstellen der beteiligten Dienste kommen.

## Wenn das klappt, haben wir einen MVP

1. **Lea veröffentlicht.** Sie gibt einmal ihr Fediverse-Konto an, bestätigt es beim eigenen Dienst und lädt ihre Folien hoch. Sie prüft die private Vorschau und gibt den Vortrag frei.
2. **Sam sieht Folie 17.** Lea kündigt den Vortrag mit ihrem Konto an und teilt die ausgewählte Folie als Bild darunter. Sam sieht das Bild in der eigenen App. Der Link öffnet die Folie ohne Anmeldung.
3. **Beide reden miteinander.** Sam fragt unter dem Bild. Lea antwortet im Player. Sam antwortet aus der eigenen App zurück. Beide sehen, wer wem geantwortet hat. Ein Like oder Boost im Player gilt immer dem Vortrag. Niemand braucht zum Reagieren ein neues Konto.
4. **Das Publikum ergänzt den Vortrag.** Robin bietet den PeerTube-Link ab 12:43 an, Jo einen Pixelfed-Beitrag. Lea entscheidet je Link. Die Medien bleiben bei ihren Diensten.
5. **Das Zitat bleibt richtig.** Lea fügt eine Folie ein. Die Suche findet „Polarlicht“ jetzt auf v2/18. Der alte Link, das Bild und das Gespräch bleiben auf v1/17.

[Die Geschichte im Detail](ux/fediverse.md) · [Erster Upload](ux/erstes-hochladen.md) · [Abnahme](../specs/fedistage-mvp/SPEC.md) · [Arbeitsliste](../openspec/changes/add-fedistage-mvp/tasks.md)

## Wie wir klein anfangen

**Zuerst Schritt 3 prüfen.** Ein Testbeitrag, ein Folienbild und zwei unabhängige Heimserver genügen. Ein vorhandener Mastodon-Server kann den öffentlichen Gesprächsbaum liefern. Wir gleichen den Verlauf im Player mit den Originalen ab. Erst wenn dabei ein wesentlicher Beitrag fehlt, untersuchen wir, was dem vorhandenen Weg fehlt. [Befunde und Grenzen](fediverse-praxis.md) · [Vorschlag zum Gespräch](adr/0010-gespraech.md)

**Dann die Folien anschließen.** Ein gemeinsamer Weg für PDF, PPTX und ODP, angefangen mit PDF. Eine dunkle, responsive Oberfläche auf Deutsch und Englisch, mehrere Vorträge je Profil, Volltextsuche, feste Links und eine eigene Bildvorschau je Folie. Dateien bleiben bei der App. Für ein Materialangebot genügt ein Link.

**Ein Anmeldeweg zuerst.** Wir erproben OAuth mit vorhandener Sitzung auf einem kompatiblen Dienst, zuerst Mastodon. Friendica, Pixelfed und PeerTube bleiben weitere Prüfziele. Für Fotos und Aufzeichnungen genügt schon der öffentliche Beitragslink. Ein neues Anmeldeverfahren führen wir erst bei einer beobachteten Lücke ein.

## Was warten kann

| Wann | Umfang |
|---|---|
| Vor dem öffentlichen Pilot | Lizenzpflichten, Datenschutz, Moderation, Löschung, sichere Importumgebung, Sicherung und Wiederherstellung sowie Installation und Update auf Linux und Cloudron prüfen. Eigene Instanz per Cloudron CLI auf `https://fedistage.wolkenbar.de`, nur mit Auftrag. |
| Bei echtem Bedarf | Weitere Anmeldeverfahren, eigene ActivityPub-Zustellung, detaillierte Statistik, ZIP-Export, automatische Medienprüfung, Mehrfachangebote, Speicherkontingente und besondere Bediengesten. |

Der MVP ist eine kontrollierte Vorführung. Private Entwürfe, sichere Anmeldung, isolierter Import, bewusste Freigabe und Schutz privater Nachrichten gelten von Anfang an. Für den 40C3 verwenden wir erfundene Inhalte. Externe Proben brauchen freigegebene Testkonten und Ziele. Eine Simulation wird als solche gekennzeichnet.

## Entscheidungen

[ADR-0001](adr/0001-verteilung.md) ist angenommen: eine gemeinsame GitHub-Quelle für unabhängige Installationen und Updates. Alle technischen ADRs sind Vorschläge. Der [technische Entwurf](../openspec/changes/add-fedistage-mvp/design.md) beschreibt den MVP. Die [Betriebsunterlagen](betrieb.md) und die [weiteren Ansichten](ux/README.md) dienen dem späteren Ausbau. Das [Klickmodell](ux/index.html) bleibt ein früherer Entwurf. Weitere Visuals warten bis nach der Textprobe.

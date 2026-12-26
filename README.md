# FediStage

**Ein Vortrag, viele Dienste, ein Gespräch.**

> „Dieser Dienst soll erstmalig zeigen, wie das Fediverse zusammenarbeiten könnte wenn sich alle mal anstrengen würden.“

Du fragst auf Mastodon nach einer Folie. Die Vortragende antwortet direkt neben der Folie und zeigt dir die passende Stelle auf PeerTube. Jemand aus dem Publikum bietet Fotos von Pixelfed an. Alle behalten ihre Konten und die Kontrolle über ihre Beiträge.

Der Vortrag bringt diese freien Dienste zusammen. Jede Community soll FediStage selbst betreiben können. Lesen, Suchen und Zitieren bleiben anonym möglich.

**Stand: MVP als Testinstanz auf <https://fedistage.wolkenbar.de>.** Noch kein Release.

![Player mit Folie 17 aus dem Demo-Vortrag und dem Gespräch aus dem Fediverse](docs/screenshots/player-desktop.png)

## Was der MVP kann

| Funktion | Was das ermöglicht |
|---|---|
| Vorhandenes Fediverse-Konto (Mastodon-API) | Ein Kontofeld, keine eigenen Passwörter. Schreibrechte erst bei der jeweiligen Aktion. |
| PDF, PPTX und ODP | Isoliert aufbereiten, privat prüfen, dann veröffentlichen. Ausgeblendete Folien und Notizen bleiben draußen. |
| Volltextsuche und feste Links | Jede Folie hat eine Adresse mit Bildkarte. Alte Links zeigen auch nach einer Korrektur dieselbe Folie. |
| Gespräch je Vortrag | Ankündigen, Folie als Bild posten, aus der eigenen App oder im Player antworten. Likes und Boosts auch je Kommentar. |
| Material | PeerTube- oder Pixelfed-Link vorschlagen; sichtbar erst nach Zustimmung. |
| Oberfläche | Dunkel, für Telefon und Desktop, Deutsch und Englisch. Lesen ohne Anmeldung. |

## Ausprobieren

Voraussetzungen (Linux): `uv`, LibreOffice Impress, poppler-utils, bubblewrap mit User-Namespaces, `prlimit`, gettext. Details in [docs/entwicklung.md](docs/entwicklung.md).

```sh
git clone https://github.com/rstockm/fedistage.git && cd fedistage
make demo   # richtet alles ein und lädt den Demo-Vortrag
make dev    # http://localhost:8000
```

Lesen und Suchen (etwa nach *Polarlicht*) gehen sofort. Die vollständige Anmeldung mit echten Konten ist noch nicht erprobt, und Beiträge von einer lokalen Instanz enthielten Links, die nur auf diesem Rechner funktionieren. `make smoke` spielt die ganze Geschichte mit simulierten Gegenstellen durch. Die Demo-Dateien liegen in [demo/](demo/).

```sh
make check        # Format, Lint, Django-Prüfungen, Tests
make smoke        # Browser-Durchlauf (braucht Chromium)
make screenshots  # erneuert die Bilder dieser README
```

## Die Ansichten

Gestaltung nach dem [Styleguide „Graphit“](docs/styleguide.md). Alle Bilder stammen aus `make screenshots` (Stand 26. Dezember 2026): echte App, Demo-Vortrag, **erfundene Konten auf simulierten Servern**.

| Start | Suche | Profil |
|---|---|---|
| ![Startseite mit veröffentlichten Vorträgen](docs/screenshots/start-desktop.png) | ![Suchtreffer für Polarlicht auf Folie 18 der neuen Fassung](docs/screenshots/suche-desktop.png) | ![Öffentliches Profil der Vortragenden](docs/screenshots/profil-desktop.png) |

| Anmelden | Hochladen | Private Vorschau |
|---|---|---|
| ![Anmeldung mit einem Fediverse-Kontofeld](docs/screenshots/anmelden-desktop.png) | ![Upload-Formular für PDF, PPTX und ODP](docs/screenshots/hochladen-desktop.png) | ![Private Vorschau mit Lesetext und Alternativtext je Folie](docs/screenshots/vorschau-desktop.png) |

| Meine Vorträge | Verwalten |
|---|---|
| ![Eigene Vorträge und offene Materialvorschläge](docs/screenshots/meine-desktop.png) | ![Vortrag verwalten: neue Fassung, Ankündigung, Rückzug](docs/screenshots/verwalten-desktop.png) |

<details>
<summary>Mobilansichten</summary>

| Player | Verwalten | Suche |
|---|---|---|
| ![Player am Telefon](docs/screenshots/player-mobil.png) | ![Verwaltung am Telefon](docs/screenshots/verwalten-mobil.png) | ![Suche am Telefon](docs/screenshots/suche-mobil.png) |

| Start | Profil | Anmelden |
|---|---|---|
| ![Startseite am Telefon](docs/screenshots/start-mobil.png) | ![Profil am Telefon](docs/screenshots/profil-mobil.png) | ![Anmeldung am Telefon](docs/screenshots/anmelden-mobil.png) |

| Hochladen | Vorschau | Meine Vorträge |
|---|---|---|
| ![Upload am Telefon](docs/screenshots/hochladen-mobil.png) | ![Private Vorschau am Telefon](docs/screenshots/vorschau-mobil.png) | ![Eigene Vorträge am Telefon](docs/screenshots/meine-mobil.png) |

</details>

## Grenzen

- Erprobt ist ein Anmeldeweg (Mastodon-API). Ein [echter Lauf über drei Server](docs/proben/gespraech.md) war erfolgreich; die Zustimmungsseite im Browser bei echten Diensten ist noch nicht erprobt. Friendica, Pixelfed und PeerTube sind als Anmeldedienste ungeprüft.
- Der Heimdienst entscheidet mit, welche Antworten sichtbar sind.
- Noch nicht für öffentlichen Betrieb: keine Moderation, Löschfristen oder Datenschutzseiten, keine Wiederherstellungsprobe, Auf Cloudron läuft der Import mit der schwächeren Landlock-Sandbox ([ADR-0004](docs/adr/0004-dokumentimport.md)).
- Wischen ist noch nicht auf echten Telefonen getestet.

## Mehr lesen

- [Die Vorführung und sechs Nutzerwege](docs/ux/fediverse.md) · [Was Cards und Schnittstellen leisten](docs/fediverse-praxis.md)
- [Mitmachen / Contribute](CONTRIBUTING.md) · [Projektplan](docs/projektplan.md) · [OpenSpec](openspec/changes/add-fedistage-mvp/proposal.md) · [Abnahme](specs/fedistage-mvp/SPEC.md) · [ADRs](docs/adr/)
- [Inventar](docs/sbom-system.md) · [Vergleich mit Cosmoslide und SlideFed](docs/vergleich-slidefed-cosmoslide.md)
- Betrieb (Entwurf): [gemeinsam](docs/betrieb.md) · [Linux](docs/linux.md) · [Cloudron](docs/cloudron.md)
- Früher Entwurf mit Beispieldaten: [Klickmodell](docs/ux/index.html) und [Ansichten](docs/ux/README.md)

## Historisches Pitchmaterial zur Namenswahl

[![Pitchmaterial: links drei Folien zu OneSlideBack mit Diaprojektor, rechts drei Folien zu FediStage mit Scheinwerfer und Raumstation](40C3/Vorschau.jpg)](40C3/40C3-Name-Vote.pdf)

[Vorführ-PDF](40C3/40C3-Name-Vote.pdf) · [PowerPoint mit Notizen](40C3/40C3-Name-Vote.pptx) · [Sprechzettel](40C3/40C3-Sprechzettel.pdf)

Das Bild zeigt die beiden Markenideen.

## Lizenz

Ziel ist ein Open-Source-Projekt. Die Projektleitung legt die Lizenz vor der Öffnung für externe Codebeiträge fest. Die [Stückliste der Präsentationen](40C3/Material/Folien.cdx.xml) und die [Lizenz der verwendeten Schrift](40C3/Material/Liberation-OFL.txt) beziehen sich auf das Pitchmaterial.

## Mitmachen und Lizenz

Wie mehrere Menschen und ihre Agenten parallel arbeiten, steht in [CONTRIBUTING.md](CONTRIBUTING.md). Sicherheitslücken bitte nach [SECURITY.md](SECURITY.md) melden.

Copyright © 2026 Ralf Stockmann und Mitwirkende. FediStage steht unter der [GNU Affero General Public License 3.0 oder neuer](LICENSE). Fremdkomponenten behalten ihre eigenen Lizenzen, siehe [Inventar](docs/sbom-system.md).

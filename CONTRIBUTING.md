# Mitmachen auf dem 40C3

**Quick start in English:** FediStage aims to show how free services can work together. Ask about slide 17 in your Fediverse app. Read the reply beside the slide, jump to 12:43 on PeerTube and offer the speaker your Pixelfed photos. Keep your own account. Now insert a slide: search should find *Polarlicht* on slide 18 while the original conversation still points to slide 17.

The Django MVP is built: prerequisites, variables and commands are in [docs/entwicklung.md](docs/entwicklung.md), internal interfaces in [docs/schnittstellen.md](docs/schnittstellen.md). The [clickable prototype](docs/ux/index.html) is an older local HTML file with fictional data; its slide counters and discussion are outdated. Review the [Fediverse journeys](docs/ux/fediverse.md) for the plan, suggest missing cases in English or German, or review the [Linux installation notes](docs/linux.md) as an independent operator. Contributions are welcome under AGPL-3.0-or-later. Fork, run `make demo`, pick an issue and open a small pull request. Never share credentials, private presentations or account details.

## Eine Aufgabe wählen

Die MVP-App ist gebaut. Offen sind vor allem diese Prüfungen. Jede braucht eine zweite Person, die das Ergebnis nachvollziehen kann.

| Thema | Einstieg | Fertig, wenn … |
|---|---|---|
| **Textprobe** · zu zweit | „Licht über dem Hackspace“ mit zwei Menschen durchspielen und alle Texte vorlesen. | Unklare oder falsche Formulierungen sind notiert und korrigiert. |
| **Echte Telefone** | Den Demobestand auf echten Telefonen öffnen und wischen. | Wischen, Zurückkehren und Lesbarkeit funktionieren ohne Maus. |
| **Anmeldung im Browser** | Die Anmeldung bei einem echten Dienst im Browser durchspielen, nur mit Einwilligung und Testkonto. | Anmeldung, Rückkehr und der Fehlerfall sind beschrieben. |
| **Weitere Dienste** | Neben den vorhandenen Diensten weitere Fediverse-Dienste prüfen. | Ergebnisse sind in [docs/fediverse-praxis.md](docs/fediverse-praxis.md) ergänzt. |

## So kommen wir uns nicht in die Quere

Git ist die einzige Stelle, an der Arbeit zusammenläuft. Welchen Editor oder Agenten du nutzt, ist egal.

| Du hast | So gehst du vor |
| --- | --- |
| Einen eigenen Laptop | Forken, `make demo`, mit eigenem Agenten und eigenem API-Key arbeiten. |
| Kein Setup | Die Projektleitung fragen. Eine gehostete Umgebung wird nur je Person getrennt vergeben, nie mit gemeinsamen Keys oder Deploy-Zugängen. |

1. **Issue nehmen:** eine Person je Issue, vor dem Start zuweisen lassen oder kommentieren. Zu zweit ist gern gesehen.
2. **Branch:** im Fork, `thema/kurzbeschreibung`, von aktuellem `main`.
3. **Klein bleiben:** ein nachvollziehbarer Fall je Pull Request, lieber heute klein als morgen groß.
4. **Prüfen:** `make check`; bei Abläufen oder UI zusätzlich `make smoke`.
5. **Pull Request:** Vorlage ausfüllen. Die CI muss grün sein, die Projektleitung führt zusammen. Ein Merge löst kein Deployment aus.

Konfliktstellen:

- `models.py` und Migrationen: höchstens ein offenes Issue mit Label `migration`.
- `static/app.css` und `locale/en/LC_MESSAGES/django.po`: nur betroffene Zeilen ändern.
- `docs/screenshots/` und `docs/sbom*`: erneuert nur die Projektleitung auf `main`. Screenshots eigener Änderungen an den Pull Request hängen.
- Größere Verhaltensänderungen bekommen einen eigenen Change unter `openspec/changes/`. `openspec/specs/` erst beim Archivieren fortschreiben.
- Neue Laufzeitdienste, Sicherheits-, Daten- oder Betriebsentscheidungen: ADR unter `docs/adr/` vorschlagen; angenommen wird es von der Projektleitung.

Auf demselben Rechner für zweite Arbeitskopien `git worktree` nutzen. `make dev` (Port 8000) und `make smoke` (Port 8765) haben feste Ports und laufen dort nicht doppelt.

Architektur und Prozessdokumente auf Deutsch, Code und Commit-Betreff auf Englisch. Bei Sprachbarrieren hilft die Projektleitung. Mit deinem Beitrag stellst du ihn unter AGPL-3.0-or-later und versicherst, dass du das darfst, auch für vom Agenten erzeugten Code.

Befehle und Variablen: [docs/entwicklung.md](docs/entwicklung.md). Ein echter Anmeldeversuch erfolgt nur mit Einwilligung und Testkonto.

## Demo, Screenshots und Datenschutz

Das Beispiel „Licht über dem Hackspace“ ist erfunden. Keine privaten Vorträge, Token, persönlichen Profile, Standortdaten oder Screenshots aus echten Sitzungen einreichen. Sicherheitsprobleme nach [SECURITY.md](SECURITY.md) privat melden.

`make screenshots` erneuert die Aufnahmen in `docs/screenshots/` aus dem erzeugten Demobestand. Abgedeckt sind die Hauptabläufe Suche, Folie, Profil, Anmeldung, private Vorschau, Veröffentlichung, Gespräch und Materialangebot. Richtwerte: 1.440 × 900 und 390 × 844; Bedienbarkeit zusätzlich bei 320 CSS-Pixeln prüfen. Echte Aufnahmen mit synthetischen Konten in `docs/screenshots/` versionieren, mit Alternativtext relativ verlinken und bei Änderungen erneuern (durch die Projektleitung auf `main`). Wenn ein Anmeldebereich nicht reproduzierbar ist, die Lücke nennen. Keine gestalteten Ersatzbilder als App-Screenshots ausgeben.

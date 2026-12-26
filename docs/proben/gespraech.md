# Probe 1.2: Das Gespräch über zwei Server

**Stand:** 24. Dezember 2026 · **Status:** echter Lauf durchgeführt. Gespräch vollständig, ein Befund bei Kommentar-Likes.

Diese Probe prüft die Kernannahme des [MVP](../projektplan.md): Reicht der öffentliche Gesprächsverlauf auf dem Heimserver der vortragenden Person, um Sams Frage, Leas Antwort, Sams Rückfrage und Jos Antwort samt Reaktionen im Player zu zeigen? Das Skript [`scripts/probe-conversation.py`](../../scripts/probe-conversation.py) spielt die Geschichte über die dokumentierten Mastodon-API-Methoden durch und vergleicht anschließend die Sicht des Ursprungsservers mit den Originalen auf den Heimservern.

## Was die Probe braucht

- **Drei Testkonten auf mindestens zwei unabhängigen Servern**, die die Mastodon-API anbieten:
  - **Lea** (Vortragende, Ursprungsserver): veröffentlicht Hauptbeitrag und Bildantwort.
  - **Sam** (anderer Server): fragt unter dem Bild, reagiert und antwortet auf Lea.
  - **Jo** (weiterer Server, am besten ein dritter): fragt Sam unter dem Bild und reagiert. Jo darf auf Sams Server liegen; auf Leas Server nicht.
- **Öffentliche Profile** und öffentliche Beiträge. Keine geschützten Konten, keine geschlossene Föderation, keine stummen oder blockierten Gegenstellen.
- **Freigabe** durch die Betreiber der Testkonten und Server für diese öffentlichen synthetischen Beiträge.
- Ein **Token je Konto** mit mindestens diesen Rechten:
  - Lea: `read:accounts`, `read:search`, `read:statuses`, `write:statuses`, `write:media`
  - Sam: `read:accounts`, `read:search`, `read:statuses`, `write:statuses`, `write:favourites`
  - Jo: `read:accounts`, `read:search`, `read:statuses`, `write:statuses`, `write:favourites`

  In der Mastodon-Oberfläche lassen sich die Leserechte auch über `read` abdecken. Rebloggen braucht `write:statuses`. Die Tokens werden nur für die Probe verwendet und nicht im Repository abgelegt. Ein Token entsteht in der Mastodon-Oberfläche unter **Einstellungen → Entwicklung → Neue Anwendung**; die Rückleitungsadresse ist für diese Probe beliebig (z. B. `urn:ietf:wg:oauth:2.0:oob`), kopiert wird das angezeigte Zugriffstoken.

## Tokens bereitstellen

Die Tokens werden als Umgebungsvariablen gelesen. Am besten in einer Datei außerhalb des Repositories mit Modus `0600`:

```sh
cat > /tmp/opencode/fedistage-probe.env <<'EOF'
FEDISTAGE_PROBE_LEA_URL=https://lea.example
FEDISTAGE_PROBE_LEA_TOKEN=…
FEDISTAGE_PROBE_SAM_URL=https://sam.example
FEDISTAGE_PROBE_SAM_TOKEN=…
FEDISTAGE_PROBE_JO_URL=https://jo.example
FEDISTAGE_PROBE_JO_TOKEN=…
EOF
chmod 600 /tmp/opencode/fedistage-probe.env
set -a; . /tmp/opencode/fedistage-probe.env; set +a
```

Es werden keine Tokens in `state.json` oder in den Bericht geschrieben. Der Zustandsordner wird mit Modus `0700` angelegt.

## Ablauf

```sh
python3 scripts/probe-conversation.py
```

Das Skript tut Schritt für Schritt, was die Planung für FediStage beschreibt:

1. Es prüft Tokens, Konten und Serverversionen. Lea und Sam müssen auf verschiedenen Servern liegen, Jo nicht auf Leas Server.
2. Lea legt den öffentlichen Hauptbeitrag an. Danach lädt sie das synthetische Testbild [`scripts/probe-slide.png`](../../scripts/probe-slide.png) mit Alternativtext hoch und postet es als direkte Bildantwort mit Festlink darunter.
3. Sam löst die Bildantwort per Suche auf seinem Server auf und fragt öffentlich unter dem Bild. Lea löst Sams Frage auf ihrem Server auf und antwortet im Player. Sam antwortet auf Leas Antwort; Jo auf Sams erste Frage.
4. Zwischen den Schritten beobachtet das Skript den öffentlichen `context` des Hauptbeitrags **ohne Token** auf Leas Server. Es hält fest, wann welcher Beitrag erscheint, ob eine `Mastodon-Async-Refresh`-Kopfzeile zum Nachladen führt und ob alle fünf Antworten ankommen.
5. Sam und Jo setzen über ihre Heimserver Likes und Boosts am Vortrag, Sam zusätzlich ein Like an Bild und Leas Antwort, Jo ein Like an Sams Frage. Danach wird gewartet, bis der Ursprungsserver die erwarteten Zahlen zeigt.
6. Zum Schluss vergleicht das Skript den Verlauf auf Leas Server mit den Originalen auf den jeweiligen Heimservern: Vollständigkeit, Dubletten, direkte Vorgänger, Urheber, Sichtbarkeit, Bild samt Alternativtext und Link sowie Likes und Boosts.

Alle Beiträge tragen die Kennung `[FediStage-Test 1.2 <Lauf-ID>]` und verlinken auf reservierte `.example`-Adressen. Es werden keine echten Vortragsdaten veröffentlicht.

## Ergebnis und Bericht

Der Lauf endet mit Exit-Code `0` bei **BESTANDEN** und `1` bei **NICHT BESTANDEN**; `2` bedeutet Eingabe- oder Bedienfehler. Der Bericht liegt standardmäßig unter `/tmp/opencode/fedistage-probe-1.2/`:

- `report.md` – lesbarer Bericht mit Baum, Prüfliste, Reaktionszahlen und Abrufprotokoll
- `report.json` – dieselben Daten maschinenlesbar
- `state.json` – Zuordnung der angelegten Beiträge für Fortsetzung und Aufräumen (ohne Tokens)

Ein Abbruch lässt sich durch einen erneuten Aufruf mit demselben Zustandsordner fortsetzen. Bereits angelegte Beiträge werden über ihre gespeicherten Kennungen und `Idempotency-Key` wiederverwendet, nicht doppelt gepostet.

**Grenzen des Berichts:** Der Stand gilt für den Zeitpunkt des Abrufs. Öffentliche Reaktionszählungen können auf Servern unterschiedlich aktuell sein. Fehlende Beiträge oder abweichende Zählungen sind Befunde. Der anonyme Abruf entspricht der geplanten anonymen Lesesicht; verweigert der Server ihn, liest das Skript mit Leas Token weiter und vermerkt das als Fehler in der Prüfung „Ursprungsserver liefert den Kontext ohne Token“.

## Aufräumen

Die Testbeiträge sind öffentlich und bleiben bestehen, bis sie ausdrücklich entfernt werden:

```sh
set -a; . /tmp/opencode/fedistage-probe.env; set +a
python3 scripts/probe-conversation.py --cleanup
```

Das löscht alle sechs Beiträge über die Heimserver der jeweiligen Verfasser (mit `delete_media=true`), jos Antwort zuerst, den Hauptbeitrag zuletzt. Kopien auf fremden Servern können kurz nachhängen. Danach `state.json` nicht mehr für einen neuen Lauf verwenden; der nächste Aufruf beginnt automatisch einen neuen Lauf.

## Echter Lauf vom 24. Dezember 2026

Lauf `fs12-4784c2`. Lea auf chaos.social (Mastodon 4.7.10), Sam auf openbiblio.social (4.7.10), Jo auf mastodon.social (5.0.4). Die Testbeiträge wurden danach gelöscht.

```text
Hauptbeitrag (Lea)
└─ Bildantwort Folie 17 (Lea)
   └─ Sams Frage
      ├─ Leas Antwort
      │  └─ Sams Rückfrage
      └─ Jos Antwort
```

| Prüfung | Ergebnis |
|---|---|
| Alle Beiträge ohne Token im Verlauf, keine Dubletten | OK, spätestens 18 s nach dem letzten Beitrag |
| Direkte Vorgänger, Urheber, Sichtbarkeit | OK |
| Bild, Alternativtext, Festlink | OK |
| Likes und Boosts am Vortrag | OK, je 2 |
| Likes an Kommentaren | **Abweichung:** Jos Like an Sams Frage steht auf openbiblio.social (1), auf chaos.social nicht (0), auch bei der Nachkontrolle |

**Befund:** Ein Like geht an den Server des gelikten Beitrags. Die Zahlen an fremden Kommentaren sind beim Ursprungsserver daher unvollständig. Likes an Leas eigenen Beiträgen waren vollständig.

**Nicht belegt:** Lea und Sam folgen sich gegenseitig. Das kann die Zustellung von Jos Antwort an chaos.social begünstigt haben. Ein Lauf ohne Folgebeziehungen zum Ursprungsserver steht aus. Die Testantworten enthielten außerdem keine `@`-Erwähnungen, wie sie Mastodon-Oberflächen üblicherweise vorausfüllen.

**Entscheidung:** Likes und Boosts je Kommentar beim Server des Kommentars abfragen ([ADR-0007](../adr/0007-statistik.md)).

## Lauf mit dem Code der App

Am 24. Dezember 2026 lief die Geschichte zusätzlich durch die Views der fertigen App (`scripts/live-check.py`): Demo-PDF hochladen, veröffentlichen, ankündigen, Folie 17 als Bild posten, Frage, Antwort, Rückfrage, Likes. Vortragendes Konto war ein Testkonto auf mastodon.social, dazu je ein Konto auf openbiblio.social und chaos.social. Alle Prüfungen waren erfolgreich, auch das Like an der Frage des zweiten Kontos; die fünf Testbeiträge wurden gelöscht. Die Zustimmungsseite der Dienste im Browser wurde dabei übersprungen (vorbereitete Tokens).

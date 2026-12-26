# FediStage aus Sicht der Nutzenden

**[Ein Vortrag, viele Dienste, ein Gespräch](fediverse.md)** und der [erste Upload](erstes-hochladen.md) sind die Textprobe für den MVP. Diese Übersicht zeigt auch spätere Ideen: Einbettung, Export, Downloads, Moderationsoberfläche und private Aufrufzahlen. Klickmodell und Screenshots zeigen den früheren Stand mit Folienzählern und simulierter lokaler Diskussion.

**Wo verwalte ich meine Folien?** Nach der Anmeldung oben **Meine Vorträge** wählen. Am eigenen Vortrag führt **Verwalten** zu Fassungen, Material und Rückzug. Unter **Anfragen** stehen die Vorschläge aus dem Publikum. Für unveröffentlichte Vorträge gibt es **Entwurf fortsetzen**.

[Klickmodell öffnen](index.html) · [User Journeys](#user-journeys) · [Erster Upload im Detail](erstes-hochladen.md) · [Alle Ansichten](#alle-ansichten) · [Rechte](#wer-darf-was)

**Entwurf mit Beispieldaten, keine laufende Web-App.** In der lokalen Kopie `docs/ux/index.html` direkt im Browser öffnen. Auf GitHub wird die HTML-Datei als Quelltext angezeigt. Die obere Leiste wechselt zwischen **Profil**, **Entdecken**, **Meine Vorträge** und **Moderation**. Sie gehört nur zum Modell. Beim Wechsel zur öffentlichen Sicht zeigt das Modell die Gastansicht. Formulare, Anmeldung und Veröffentlichungen sind simuliert; es werden keine Daten übertragen oder gespeichert.

Das öffentliche Profil zeigt alle freigegebenen Vorträge als Cover-Raster. Im Modell sind sie nach Jahr gruppiert und über die Jahresfilter einschränkbar. Dieselbe Galerie dient Vortragenden als **Meine Vorträge**; dort kommen private Entwürfe, Anfragen und der Weg zu **Verwalten** hinzu.

## Wie die Oberfläche aufgebaut ist

| Publikum: Profil | Publikum: Folie | Vortragende: Meine Vorträge |
|---|---|---|
| [![Klickmodell am Desktop: öffentliches Profil mit zehn Vorträgen im Jahresraster und Reaktionen aus dem Fediverse](profil.png)](index.html#profil) | [![Klickmodell am Desktop: Folie 17, Navigation, Reaktionen je Folie, Lesetext und Diskussion](player.png)](index.html#folie17) | [![Klickmodell am Desktop: private Vortragsliste mit veröffentlichtem Vortrag, Kennzahlen und Entwurf](meine.png)](index.html#meine) |
| **Zehn Beispiel-Vorträge im Jahresraster.** Die jüngsten zuerst; die Jahresfilter funktionieren im Modell ohne JavaScript. | **Entdecken → Treffer → Folie.** Der geteilte Link springt zur Fundstelle. Die im Bild sichtbare frühere Zählweise ist überholt. | **Meine Vorträge → Verwalten.** Dasselbe Raster mit Aufrufen, Entwurf und Verwalten-Link; das öffentliche Profil zeigt nur freigegebene Inhalte. |

Die Oberfläche ist immer dunkel, unabhängig von der Systemeinstellung. Präsentationen verbinden wir mit abgedunkelten Räumen; die Farben der Folien selbst bleiben unverändert. Akzentfarben markieren nur Aktionen und Reaktionen.

### Navigation im erweiterten Entwurf

```text
FediStage
├─ Entdecken → Suche → Vortrag oder konkrete Folie
│                        ├─ Lesetext, Aufnahme und Material
│                        ├─ Folie teilen, besprechen, einbetten, Material vorschlagen
│                        ├─ Zum Vortrag: Gefällt mir, Boosten, Gespräch
│                        └─ Name der Person → öffentliches Profil mit Jahresraster
├─ Hochladen (ohne Konto: Erklärung und Anmeldung)
│  └─ leere Übersicht → Datei und Angaben → Verarbeitung → private Vorschau → Freigabe
├─ Meine Vorträge (Jahresraster mit Filter)             [angemeldet]
│  ├─ Entwurf fortsetzen → Vorschau oder Fehler beheben
│  ├─ Anfragen → Link prüfen, annehmen oder ablehnen
│  └─ Verwalten → Fassungen, Material, Diskussion, Downloads und Rückzug
├─ Meine Vorschläge → Stand prüfen, zurücknehmen        [Identität bestätigt]
└─ Kontomenü
   ├─ Öffentliches Profil ansehen
   ├─ Konto und Sprache, abmelden, Konto löschen
   └─ Moderation → Meldungen → Einzelfall              [nur mit Rolle]
```

Auf dem Telefon bleibt die Folie oben. Darunter folgen Navigation und „Diese Folie teilen“, dann Text und Diskussion. Auf breiten Bildschirmen kann das Gespräch neben der Folie stehen. **Meine Vorträge** bleibt mobil direkt erreichbar. Die Verwaltung wird einspaltig; Verwalten erfordert weder eine Wischgeste noch ein verstecktes Kontextmenü. Die Galerie zeigt mobil zwei Spalten, unter 380 Pixeln eine.

| [Meine Vorträge](index.html#meine) | [Verwalten](index.html#verwalten) | [Private Vorschau](index.html#vorschau) |
|---|---|---|
| ![Mobiler Entwurf: Vortragsliste und Einstieg zum Hochladen](meine-mobil.png) | ![Mobiler Entwurf: Aktionen für einen einzelnen Vortrag](verwalten-mobil.png) | ![Mobiler Entwurf: private Kontrolle vor der Freigabe](vorschau-mobil.png) |

## User Journeys

Die Links führen zu ausgewählten Momenten im früheren Klickmodell. Jede Geschichte hat einen eigenen Ausgangszustand. Für die erste Vorführung zählt die [kurze Abnahmeliste](../../specs/fedistage-mvp/SPEC.md).

### 1. „Ich erinnere mich nur an das Wort Polarlicht.“

**Sam, ohne Konto.** [Entdecken](index.html#entdecken) → [Suchtreffer](index.html#treffer) → [Folie 17](index.html#folie17) → **Diese Folie teilen**.

Sam sieht den Treffer mit Vorschaubild, Textausschnitt, Vortrag und Foliennummer. Auch beim Blättern gehören die angezeigten Likes, Boosts und Kommentare zum gesamten Vortrag. Sam schickt Jo die feste Adresse. Eine passende Karte zeigt die Folie schon im unterstützten Client. Jo sieht beim Öffnen ohne Anmeldung dasselbe Bild und denselben Text. „Vortrag teilen“ verschickt die Hauptadresse. Bei fehlendem Treffer bleiben Suchbegriff und Filter erhalten. Bei einem zurückgezogenen Vortrag erklärt die Seite den Rückzug.

**UX-Versuch:** Im Modell den Übergang ein- und ausschalten. Findet Sam nach dem Wechsel von der Fundstelle zu Folie 16 und zurück zur Trefferliste die vorige Stelle wieder? Auch bei reduzierter Bewegung muss das gelingen.

### 2. „Mein Vortrag ist vorbei. Wo lade ich die Folien hoch?“

**Lea, zum ersten Mal hier.** **Hochladen** → [Einstieg](index.html#start) mit Kontofeld → Bestätigung beim Heimdienst → [leere Übersicht](index.html#leer) → [Datei und Angaben](index.html#hochladen) → [private Vorschau](index.html#vorschau) → [Freigabe](index.html#fertig).

**Im Detail:** [Vom leeren Besuch zur ersten Veröffentlichung](erstes-hochladen.md) beschreibt Zero State, Konto verbinden, leere Übersicht, Assistent, Fehlerfälle und Abnahmekriterien.

„Hochladen“ bietet ein Feld für das bestehende Konto. Nach der Bestätigung bei der eigenen Instanz sieht Lea die Übersicht mit genau einer Upload-Aktion. Titel und Sprache sind vorbelegt. Ab **„Datei gesichert“** kann Lea den Tab schließen. Lea prüft Folien, Lesetext und Nutzungsrechte. **Veröffentlichen** erzeugt Fassung 1, Adresse, Profil- und Sucheintrag. Mit **Im Fediverse ankündigen** kann Lea anschließend selbst den Vortragsbeitrag senden.

**Wenn etwas schiefgeht:** Ein Abbruch der Anmeldung führt zum Einstieg zurück. Bei fehlgeschlagenem Import bleibt der Entwurf privat; Lea sieht den Grund und kann eine andere Datei wählen.

### 3. „Ich muss die Folien korrigieren. Bleibt Sams Link gültig?“

**Lea, bereits angemeldet.** [Meine Vorträge](index.html#meine) → [Verwalten](index.html#verwalten) → [Neue Fassung](index.html#fassung) → prüfen → freigeben → [altes Zitat](index.html#archiv).

Lea wählt den bestehenden Vortrag und fügt eine Folie vor der Fundstelle ein. Während der Prüfung bleibt v1 sichtbar. Nach Freigabe öffnet die Hauptadresse v2. Die Suche findet „Polarlicht“ auf v2/18. Sams altes Zitat öffnet weiterhin v1/17 mit Hinweis auf die aktuelle Fassung. Der Dienst vermutet keine automatische Zuordnung zwischen verschobenen Folien.

**Wichtige Unterscheidung:** „Hochladen“ legt einen anderen Vortrag an. „Neue Fassung“ behält Vortrag, Hauptadresse, Materialien, Likes und Gespräch. Ändert sich der Stand in einem zweiten Tab, muss Lea den aktuellen Stand prüfen, bevor sie erneut freigibt.

### 4. „Die Aufzeichnung ist online. Wie ergänze ich sie?“

**Lea.** [Eigener Vortrag](index.html#vortrag) → **Verwalten** → [Materialien](index.html#material) → Link prüfen und speichern → **Öffentlich ansehen**.

Aufzeichnung, Transkript, Quellcode oder weitere Links gehören zum Vortrag. Lea prüft die Zieldomain. Die Aufnahme erscheint auch neben älteren Fassungen. „Ab 12:43 ansehen“ gehört zur ausdrücklich verknüpften Folie. Eine ungültige URL bleibt mit einer Fehlermeldung im Formular. [So bieten Robin und Jo eine Aufzeichnung und Fotos an.](fediverse.md)

### 5. „Ich habe eine Frage zu genau dieser Folie.“

**Jo, über Sams Link.** [Folie 17](index.html#folie17) → **Frage zu Folie 17** → falls nötig Heimkonto verbinden → **Öffentlich antworten**.

Jo kann auch direkt im eigenen Dienst auf den Bildbeitrag antworten. Beim Schreiben im Player bleiben Fundstelle, beantworteter Beitrag und Text erhalten. Erst der bewusste Klick auf „Öffentlich antworten“ sendet die Antwort über den Heimdienst. Die zulässigen Antworten erscheinen mit Einrückung und Link zum jeweiligen Original. Jo braucht keine eigene Vortragsverwaltung. Der Bezug zu v1/17 bleibt auch nach einer Korrektur erhalten. Bei geschlossener Diskussion erklärt die Seite den Grund und lässt den Text zum Kopieren stehen.

### 6. Später: „Ich betreue das Konferenzprogramm.“

**Robin, ohne Konto.** [Folie 17](index.html#folie17) → **Einbetten** → Startfolie prüfen → HTML kopieren → im Programm [eingebetteten Player](index.html#einbettung) prüfen.

Robin testet auf dem Smartphone: Blättern, lesbarer Titel und Link zum Original funktionieren ohne Anmeldung. Das Beispiel bleibt bei v1/17. Nach einem Rückzug zeigt auch der Rahmen den Rückzug an. Einbettungen enthalten keine Kontomenüs.

### 7. Vor dem öffentlichen Pilot: „Was kann ich selbst moderieren?“

**Lea, als Vortragende.** [Verwalten](index.html#verwalten) → [Diskussion](index.html#diskussion). Lea kann einen Kommentar am eigenen Vortrag ausblenden oder die Diskussion auf FediStage schließen. Die übrigen Kommentare bleiben lesbar. Die Zahl sichtbarer Kommentare aktualisiert sich. Über Sichtbarkeit und Löschung fremder Originale entscheidet weiterhin deren Herkunftsdienst.

**Kim, in der Instanzmoderation.** Kontomenü → [Moderation](index.html#moderation) → [Meldung prüfen](index.html#meldung) → Maßnahme mit Begründung oder Meldung verwerfen. Ein gemeldeter Beitrag wird bis zur Entscheidung nicht automatisch gelöscht. Kontakt der meldenden Person und Begründung bleiben intern. Die Rolle gibt keinen Zugriff auf fremde Entwürfe.

### 8. Rückzug und späterer Export: „Ich will meine Dateien mitnehmen oder einen Vortrag entfernen.“

**Lea.** [Verwalten](index.html#verwalten) → [Downloads und Export](index.html#downloads) → privates Paket sichern → [Rückzug prüfen](index.html#rueckzug).

Nach dem Rückzug liefern die lokalen Adressen [„Vortrag zurückgezogen“](index.html#weg). Lea behält die Kontrolle über ihre bereits geposteten Bilder und Beiträge auf dem eigenen Heimdienst. Das Modell zeigt außerdem die spätere Idee, alle eigenen Fassungen vor dem Rückzug zu exportieren.

## Reaktionen aus dem Fediverse

**Ein Satz Zahlen je Vortrag.** Der Player zeigt die vom Ursprungsserver gelieferten Likes und Boosts am Vortragsbeitrag sowie die Zahl der sichtbaren Kommentare im gemeinsamen Gespräch.

- Ein kopierter Link, ein Teilen-Dialog und eine bloße Anmeldebestätigung verändern keine Zahl.
- „Zu dieser Folie“ zeigt die betreffenden Zweige. Die Zähler und das Ziel des Herzens bleiben beim ganzen Vortrag. Reaktionen auf einzelne Kommentare können dort als Kontext erscheinen.
- Jeder sichtbare Beitrag zählt einmal. Beim Neuladen gilt der aktuelle öffentliche Stand der Quelle. Eine fehlende Quelle wird kenntlich gemacht.
- Die Zahlen im früheren Modell sind erfunden. Die [Zählregeln](../adr/0007-statistik.md) und die [Nutzerwege](fediverse.md) beschreiben die geplante Version.

## Alle Ansichten

Die Pfade gehören zum erweiterten Entwurf einschließlich späterer Funktionen. Die `#…`-Sprungziele des Klickmodells dienen ausschließlich der Navigation in der Dokumentation.

| Ansicht und Adresse | Sichtbarkeit und Hauptaktion |
|---|---|
| **Entdecken** `/` · **Ergebnisse** `/search/?q=…` | Öffentlich. Suchen, filtern, Treffer öffnen. |
| [Öffentliches Profil](index.html#profil) `/u/{account}/` | Name, Heimprofil und freigegebene Vorträge im Jahresraster mit Boosts, Likes und Kommentaren je Vortrag. Keine privaten Statistiken oder Entwürfe. |
| **Vortrag** `/p/{id}/` · **Fassung** `/p/{id}/v/{n}/` | Aktueller bzw. fest zitierter Stand, Inhaltsübersicht, Material und Diskussion. |
| **Folie** `/p/{id}/v/{n}/s/{k}/` · **Einbettung** `/embed/{id}/v/{n}/s/{k}/` | Vollständige Folienseite mit Vorschau und Gesprächsbezug oder kompakter lesender Player mit Rücklink. |
| **Antwort** `/p/{id}/c/{key}/` | Öffnet die richtige Stelle im Gespräch samt Folie und Link zum Original. |
| **Material vorschlagen** `/p/{id}/suggest/` · **Meine Vorschläge** `/me/offers/` | Vortrag und Stelle vorbelegt. Private Vorschläge der bestätigten Identität ansehen oder zurücknehmen. |
| **Anmelden** `/login/` | Adresse oder Profillink, Kontonachweis, Rückkehr zur vorherigen Aufgabe. Aus dem ersten Upload führt die Rückkehr in die eigene leere Übersicht. |
| **Meine Vorträge** `/me/` | Nur eigenes Konto. Dasselbe Raster plus Aufrufe, privater Entwurf und Verwalten-Link. Im leeren Zustand eine direkte Einladung zum ersten Upload. |
| **Hochladen** `/me/new/` · **Vorschau** `/me/drafts/{draft}/` | Ohne Konto erst Zero State und Anmeldung. Danach leere Übersicht oder Assistent mit zwei Schritten, Verarbeitungsstand, Korrektur, Fehlerbehebung und Freigabe. |
| **Verwalten** `/me/p/{id}/` | Eine eigene Verwaltungsseite je Vortrag. Fassungen und neue Entwürfe, Materialien, Diskussion, Downloadfreigaben, Export und Rückzug. Weitere Optionen öffnen sich im jeweiligen Abschnitt. |
| [Konto](index.html#konto) `/me/account/` | Bestätigte Identität, öffentliches Profil ansehen, Sprache, Abmelden und Konto löschen. |
| **Moderation** `/moderation/` · **Einzelfall** `/moderation/{report}/` | Nur Instanzmoderation. Meldungen, Entscheidungen und Sperren. |

## Wer darf was?

| Tätigkeit | Gast | Bestätigte Identität | Vortragende am eigenen Vortrag | Instanzmoderation |
|---|---|---|---|---|
| Lesen, teilen, einbetten | Ja | Ja | Ja | Ja |
| Im eigenen Dienst antworten, liken, boosten | Mit eigenem Heimkonto | Ja, soweit unterstützt | Ebenso | Ebenso |
| Direkt im Player handeln | Verbindung anbieten | Mit passender Freigabe | Mit passender Freigabe | Mit passender Freigabe |
| Material vorschlagen und Angebot lösen | Identität bestätigen | Eigene Vorschläge | Eigene Links und eingehende Anfragen | Keine Sonderrechte |
| Privaten Entwurf ansehen oder ändern | Nein | Nur mit eigener Vortragsverwaltung | Ja | Keine Sonderrechte |
| Vortragsdaten, Downloads und Export verwalten | Nein | Nur mit eigener Vortragsverwaltung | Ja | Keine Sonderrechte |
| Fremden Kommentar ausblenden | Nein | Nein | Am eigenen Vortrag | Bei Moderationsentscheidung |
| Konto eines anderen Menschen sperren | Nein | Nein | Nein | Ja |

Serverbetrieb, Sicherungen und Rollenvergabe erfolgen außerhalb dieser Ansichten. Die Anwendung prüft jede Berechtigung auch beim direkten Aufruf. Ein ausgeblendeter Menüpunkt allein schützt keine Daten.

## Prüfgrundlage

[OpenSpec: Publikation](../../openspec/changes/add-fedistage-mvp/specs/publication/spec.md) · [Player](../../openspec/changes/add-fedistage-mvp/specs/slide-player/spec.md) · [Anmeldung](../../openspec/changes/add-fedistage-mvp/specs/fediverse-login/spec.md) · [Projektplan](../projektplan.md)

[Gespräch über Dienstgrenzen](../../openspec/changes/add-fedistage-mvp/specs/federated-conversation/spec.md) · [Materialvorschläge](../../openspec/changes/add-fedistage-mvp/specs/material-offers/spec.md) · [Lokaler Import](../../openspec/changes/add-fedistage-mvp/specs/document-import/spec.md)

Die Abbildungen sind Aufnahmen des lokalen HTML-Entwurfs in Chromium mit erfundenen Daten. Zum Aktualisieren das jeweilige Sprungziel in `index.html` öffnen, bei 1.280 × 900 bzw. 390 × 844 CSS-Pixeln die gesamte Seite aufnehmen und unter demselben Namen ablegen: `profil.png`, `player.png` und `meine.png` für den Desktop, `profil-mobil.png`, `player-mobil.png`, `meine-mobil.png`, `verwalten-mobil.png` und `vorschau-mobil.png` für das Telefon. Vor der Aufnahme nach oben scrollen, damit die klebende Kopfzeile nichts überdeckt. Bei 320 CSS-Pixeln zusätzlich die Bedienbarkeit prüfen. Echte Nutzungstests und Aufnahmen der späteren Anwendung stehen noch aus.

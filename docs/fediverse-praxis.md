# Was sich für FediStage aus bestehenden Diensten übernehmen lässt

**Prüfstand 20. Dezember 2026.** Die [Geschichten zum Vortrag](ux/fediverse.md) sind die Zielsetzung. Geprüft wurden öffentliche Antworten per HTTPS, Projektquellen und Dokumentation. Es gab keinen Login, keinen Schreibzugriff und keinen Testversand. Die genannten Dienste sind Vorbilder; eine weitere Installation braucht keinen davon als zentralen Vermittler.

## Der kürzeste Versuch

Zuerst prüfen wir, ob der Heimserver der vortragenden Person schon alles für das [gemeinsame Gespräch](adr/0010-gespraech.md) liefert. Dafür reichen ein Hauptbeitrag, ein Folienbild und zwei freigegebene Heimserver. Die folgenden Methoden sind dokumentiert, ihr Zusammenspiel mit FediStage ist noch zu belegen.

| Schritt | Was der vorhandene Dienst übernimmt |
|---|---|
| Ankündigen und eine Folie zeigen | [Status anlegen](https://docs.joinmastodon.org/methods/statuses/#create). Für die gewählte Folie [Bild mit Beschreibung hochladen](https://docs.joinmastodon.org/methods/media/#v2) und per `media_ids` und `in_reply_to_id` unter den Hauptbeitrag setzen. |
| Im Player lesen | Hauptbeitrag und [öffentlichen Kontext](https://docs.joinmastodon.org/methods/statuses/#context) auf dessen Ursprungsserver abrufen. `descendants` liefert Antworten. Aus [`in_reply_to_id`, `uri`, `url`, `favourites_count` und `reblogs_count`](https://docs.joinmastodon.org/entities/Status/) ergeben sich Einrückung, Identität, Original und bekannte Reaktionen. |
| Im Player antworten | Die URI des beantworteten Beitrags auf dem eigenen Heimserver [auflösen](https://docs.joinmastodon.org/methods/search/#v2), dort die lokale ID des direkten Vorgängers verwenden und bewusst öffentlich absenden. |

**Der entscheidende Test:** Sind Sams Frage, Leas Antwort, Sams Rückfrage und Jos Antwort nach dem Aktualisieren mit den richtigen Eltern sichtbar? Stimmen die Reaktionen auf Vortrag und Kommentare mit den Testbeiträgen überein? Das muss die Vorführung zeigen. [Prüfprotokoll und Skript](proben/gespraech.md) dokumentieren den ersten echten Lauf: Der Verlauf war vollständig, ein Like an einem fremden Kommentar fehlte beim Ursprungsserver.

**Grenze:** Mastodon dokumentiert für den öffentlichen Kontext ohne Token bis zu 60 Folgebeiträge bei maximal 20 Ebenen. Seit 4.5 kann der Abruf selbst das Nachladen fehlender Antworten anstoßen. Was der Server nie erhalten hat, kann trotzdem fehlen. Für den MVP verzichten wir auf einen zweiten Synchronisationsdienst.

## 1. Cards: Die Folienseite kann die Aufgabe selbst übernehmen

**Befund:** Der [FediWings-Client](https://github.com/rstockm/fediwings) kann als statische Anwendung keine individuelle HTML-Antwort für einen geteilten Browserzustand liefern. Der separate Card Service speichert deshalb einen öffentlichen Stand und rendert eine eigene Seite plus PNG. Im lokalen Schwesterprojekt `fediwings-card-service` sind besonders `templates/cards/snapshot.html`, `apps/cards/render.py` und `apps/cards/views.py` aufschlussreich.

| Öffentliche Probe | Ergebnis beim Abruf |
|---|---|
| [Karte A](https://cards.wolkenbar.de/s/R3utEX2K/) und [Karte B](https://cards.wolkenbar.de/s/VylFDjL1/) | Beide `200`. Server-HTML mit `canonical` = `og:url` = aufgerufene Adresse, `og:type=article`, Titel, Beschreibung, absoluter Bild-URL, Typ, Maßen und Alternativtext sowie `twitter:card=summary_large_image`. |
| [PNG A](https://cards.wolkenbar.de/s/R3utEX2K/card.png) und [PNG B](https://cards.wolkenbar.de/s/VylFDjL1/card.png) | Je `200 image/png`, tatsächlich 1.200 × 630 Pixel, unterschiedliche Inhalte (544.921 bzw. 415.435 Bytes). `Cache-Control: public, max-age=31536000, immutable`. |
| Zwei geteilte Links in bestehenden öffentlichen Beiträgen: [climatejustice.global](https://climatejustice.global/api/v1/statuses/117257991684372422) und [chaos.social](https://chaos.social/api/v1/statuses/117258033986475430) | Beide Statusantworten enthielten eine `card` vom Typ `link` mit passender Zieladresse, Titel, Beschreibung, Bildbeschreibung und Maßen 662 × 348. Bei beiden war `card.image` zum Prüfzeitpunkt `null`, obwohl die [erste](https://cards.wolkenbar.de/s/GV346cDW/card.png) und [zweite](https://cards.wolkenbar.de/s/p1QRCJT2/card.png) Quelldatei mit `200` abrufbar waren. |

Die API belegt die Erkennung der Karten. Ob das Bild bei Veröffentlichung sichtbar war oder später aus einem Cache verschwand, lässt sich daraus nicht ermitteln. Die Prüfung ist lesend wiederholbar: HTML-Quelltext ohne Skripte und Cookies lesen, `og:image` separat abrufen und das Bildformat prüfen. Für die beiden Status-URLs die Felder `card.url`, `card.image`, `card.image_description` und `media_attachments` getrennt betrachten. Resultate können sich ändern.

### Übertragung auf FediStage

1. **Eine URL für Menschen und Vorschau.** `https://fedistage.wolkenbar.de/p/{id}/v/1/s/17/` liefert den Player und die Metadaten direkt im HTML. Keine weitere Share-Seite, kein Kurzlink, kein Fragment als Folienkennung. Bilder entstehen schon bei der privaten Aufbereitung. Freigabe und Sichtbarkeitsprüfung erfolgen bei FediStage. Dadurch geht kein Entwurf an Cards.
2. **Die ganze Folie zeigen.** Eine eigene PNG unter `…/s/17/card.png`, unverzerrt in 1.200 × 630 eingepasst. Position und Vortrag in Titel und Alternativtext, Kalibrierung mit Hochformat, 4:3 und 16:9. Keine wechselnden Zähler auf dem Bild. Vorzugsweise genau ein sichtbarer Folienlink im Beitrag. Mit Zustimmung und gültigem Handle kann [`fediverse:creator`](https://docs.joinmastodon.org/user/profile/) zur Person führen; Mastodon verlangt dafür auch eine Freigabe der Publikationsdomain im Profil.
3. **Zwei Wege zum Bild.** Ein kopierter Link bietet [Open Graph](https://docs.joinmastodon.org/entities/PreviewCard/). Bei **Als Bild posten** hängt Lea die gerenderte Folie mit Alternativtext direkt an die Antwort auf ihren Vortrag. Der Festlink bleibt im Text. Bei Medien oder Zitaten überspringt [Mastodons Kartendienst, Stand 4.7.3](https://github.com/mastodon/mastodon/blob/v4.7.3/app/services/fetch_link_card_service.rb) die automatische Vorschau. [FEP-8967](https://fediverse.codeberg.page/fep/fep/8967/) kann bei reinen Linkbeiträgen das gewünschte Ziel auszeichnen, soweit der sendende Dienst dies unterstützt.
4. **Rückzug ermöglichen.** Abweichend vom Jahrescache der FediWings-Bilder bei uns vor Wiederverwendung revalidieren. Bei Rückzug selbst mit altem ETag `410` statt `304`, bei Entwürfen für Fremde `404`. Aktuelle öffentliche Folien dürfen indexiert werden. Eine neue Fassung bekommt neue Karten-URLs. Fremde Kopien, Caches und die Darstellung im jeweiligen Client bleiben außerhalb unserer Kontrolle.

**Probe:** Zwei benachbarte Folien ohne JavaScript prüfen. Dann den Link und den Bildbeitrag im Testclient öffnen. Stimmen Motiv, Bildbeschreibung und Ziel auch nach der Korrektur?

## 2. Vorbilder und mögliche Erweiterungen

Für den MVP nutzen wir OAuth und die oben genannten API-Methoden. Einmalcodes, Profilmarker und zusätzliche Dialoge sind mögliche spätere Antworten auf nachgewiesene Hürden.

| Vorbild und Beleg | Was wir nutzen wollen | Grenze |
|---|---|---|
| [FediDB: Anmeldung](https://fedidb.com/platform/privacy) und [Einmalcode](https://fedidb.com/blog/2026/theres-a-bot-for-that) | Ein Feld, Bestätigung beim bekannten Dienst, als Ausweg Code per Direktnachricht vor öffentlichem Profilmarker. | Zustellung, Filter und öffentliche Profilfelder unterscheiden sich. Direktnachrichten sind kein Ende-zu-Ende-geschützter Kanal. |
| [FediTap](https://github.com/kasparsd/fedi-tap) und [Mastowall](https://github.com/rstockm/mastowall) | Einmal mit der eigenen Instanz verbinden und dann am Fundort handeln. FediTap behält das Ziel durch die Autorisierung. Der Player kennt es schon. | Keine fremde Zwischenstation und kein langlebiges Schreib-Token im Browser. |
| [WebFinger](https://www.rfc-editor.org/rfc/rfc7033), [Mastodon OAuth](https://docs.joinmastodon.org/spec/oauth/), [Scopes](https://docs.joinmastodon.org/api/oauth-scopes/) | Fähigkeiten und zuständige Herkunft ermitteln. `profile` für die Identität; nur auf ausdrücklichen Wunsch Rechte für eine bestimmte Handlung. | Die vorhandene Sitzung auf einem fremden Dienst ist für FediStage unsichtbar. Autorisierung ist eine Entscheidung der Person und ihres Heimservers. |
| [FEP-3b86: Activity Intents](https://fediverse.codeberg.page/fep/fep/3b86/) und [tatsächliche Mastodon-Ankündigung](https://github.com/mastodon/mastodon/blob/v4.7.3/app/serializers/webfinger_serializer.rb) | Ein angebotenes `Like`, `Announce` oder `Create` mit `inReplyTo` kann den passenden Dialog öffnen. `Object` öffnet den gewünschten Beitrag auf dem eigenen Server. | Entwurf. Mastodon 4.7.3 bietet im geprüften WebFinger-Code `Object` und `Create` mit `content`. Ein vorgefüllter Text ist keine Antwort, ein geöffneter Dialog keine Bestätigung. |
| [FediDB-Blog](https://fedidb.com/blog/2026/this-blog-is-on-the-fediverse) und [WordPress ActivityPub](https://github.com/Automattic/wordpress-activitypub) | Antworten aus fremden Apps als Beiträge direkt am Inhalt. FediDB verlinkt Elternbeiträge und fragt die Resonanz fremder Kommentare an deren Herkunft ab. | Eine Instanz kann Antworten verpassen. Beim Nachladen Sichtbarkeit und Moderation erneut prüfen. |
| [FEP-7888: context](https://fediverse.codeberg.page/fep/fep/7888/) und [Mastodon 4.5](https://github.com/mastodon/mastodon/releases/tag/v4.5.0) | Gespräch als abrufbare Sammlung anbieten. `replies` und verfügbare Sammlungen zum Ergänzen fehlender Antworten verwenden. | `context` allein bestätigt weder Zugehörigkeit noch Vollständigkeit. `inReplyTo` und Ursprung prüfen. |
| [PeerTube: Zeitmarken](https://docs.joinpeertube.org/api/embed-player) und [ActivityPub](https://docs.joinpeertube.org/api/activitypub) | Den bereits geteilten Link samt Startzeit übernehmen. Nur verknüpfen, kein eigenes Videohosting. | Watch-Link auf den geprüften Versionen tatsächlich abspielen; Zeit suchen und Einbettung sind unterschiedliche Fähigkeiten. Person und Videokanal unterscheiden. |

### Prüfziele für weitere Dienste

| System | Was zuerst ausprobiert wird | Getrennt zu belegen |
|---|---|---|
| Mastodon | Profilnachweis per OAuth mit PKCE; Aktion mit eigener Autorisierung; `Object` als Ausweg. | Auflösung des Vortrags und einer verschachtelten Antwort, Like/Undo, Boost/Undo, öffentlicher Antwortbaum, beide Bildwege. |
| [Friendica](https://github.com/friendica/friendica/blob/2026.05-1/doc/en/spec/api/mastodon.md) | Kompatible Endpunkte je Instanz prüfen. | Sichere Anmeldung, Berechtigungsumfang, direkte Aktion, Antwort auf Mastodon-Beitrag und Rückweg. |
| [Pixelfed](https://github.com/pixelfed/pixelfed/blob/dev/routes/api.php) | Fähigkeiten pro Server überprüfen; öffentlichen Fotobeitrag als Vorschlag testen. | Anmeldung, Textantwort ohne eigenes Bild, Favorit und Sichtbarkeitswechsel eines Fotos jeweils separat. |
| [PeerTube](https://docs.joinpeertube.org/api/rest-getting-started) | Persönlicher Account und dessen Profilnachweis; vorhandene Aufnahme mit Zeitlink. Der dokumentierte Passwortweg scheidet aus. | Anmeldeweg ohne Fremdpasswort, Rückkehr zum Entwurf, Startposition. Keine allgemeine Schreib- oder Direktnachrichtenfunktion unterstellen. |
| Anderer Dienst | Aufgelöste Fähigkeiten statt einer Liste zulässiger Marken. | Nur die tatsächlich funktionierenden Wege anbieten. Unbekannte oder blockierte Ziele erzeugen keinen fiktiven Erfolg. |

**Noch offen:** Für die MVP-Abnahme genügen ein unterstützter direkter Anmeldeweg und das vollständige Beispielgespräch über zwei unabhängig betriebene Server. Die weiteren Zeilen zeigen Prüfziele für spätere Kompatibilitätszusagen. Ein öffentlich verlinkbares Video oder Foto sagt noch nichts über die Anmeldung beim betreffenden Dienst aus.

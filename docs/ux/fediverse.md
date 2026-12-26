# Ein Vortrag, viele Dienste, ein Gespräch

**Textprobe für den MVP.** Die Personen und der Vortrag sind erfunden. Wir spielen einen Abend im Hackspace durch. Alle haben bereits ein Konto bei einem Fediverse-Dienst. Sam und Lea nutzen unterschiedliche Server. Was die Dienste tatsächlich unterstützen, halten wir in der [Praxisprüfung](../fediverse-praxis.md) fest.

## 1. Lea: „Ich bin doch schon angemeldet.“

Lea wählt **Hochladen**. Unter „Mit deinem Fediverse-Konto kannst du hier Vorträge verwalten“ steht ein einziges Feld. Lea fügt den Link zu ihrem Profil ein. `@lea@social.example` geht ebenso. Die Schaltfläche heißt jetzt **Weiter bei social.example**.

Lea ist im Browser schon dort angemeldet. Sie bestätigt den Zugriff und sieht gleich **„Verbunden als @lea@social.example“** und **„Ersten Vortrag hochladen“**. Sie hat kein weiteres Profil ausgefüllt. Wer nur lesen möchte, kommt direkt zu den Folien.

Lea lädt „Licht über dem Hackspace“ hoch. Sie prüft die [private Vorschau](erstes-hochladen.md) und veröffentlicht. Jetzt kann sie die Adresse kopieren oder **Im Fediverse ankündigen** wählen. Nur für Letzteres braucht FediStage ihre Zustimmung zum Posten. Lea sieht den Text und sendet den Beitrag mit ihrem eigenen Konto. Sobald dieser Hauptbeitrag verbunden ist, erscheinen die Gesprächs- und Reaktionsfunktionen im Player. Lesen und Teilen gehen schon vorher.

## 2. Lea: „Schau dir genau diese Folie an.“

Auf Folie 17 ist ein grüner Bogen über den Dächern zu sehen. Lea will das Bild zeigen. Unter **Diese Folie teilen** hat sie zwei Möglichkeiten:

- **Link kopieren** steht allen offen. Die Adresse führt immer zu „Folie 17 von 20 · Fassung 1“. Die Seite liefert die ganze Folie als Linkvorschau. Der empfangende Client entscheidet, ob er sie zeigt.
- **Als Bild posten** erlaubt Lea, genau diese Folie unter ihrer Ankündigung zu veröffentlichen. Sie sieht das Bild, die Beschreibung und den Link, bevor sie sendet. Danach führt **Bildbeitrag öffnen** zu genau diesem Beitrag. Die übrigen 19 Folien bleiben über ihre eigenen Adressen erreichbar.

Sam folgt Lea und öffnet die Unterhaltung in der eigenen App. Das Folienbild ist direkt am Beitrag zu sehen. Sam kann darunter antworten, ohne FediStage je besucht zu haben.

## 3. Sam und Lea: „Wer hat hier wem geantwortet?“

Sam fragt unter dem Bild nach dem Polarlicht. Beim Öffnen der Folie sieht Lea die Frage neben dem Bild. Sie wählt **Antworten**, fügt die passende Stelle der Aufzeichnung ein und sendet. Sam bekommt eine Antwort von Lea in der eigenen App. Kurz darauf sieht das Gespräch im Player so aus:

> **Sam · v1, Folie 17** · War das wirklich mit bloßem Auge sichtbar?
>
> > **Lea · Antwort an Sam** · Ja, aber viel blasser. Schau mal ab 12:43.
> >
> > > **Sam · Antwort an Lea** · Jetzt sehe ich den Unterschied.
>
> > **Jo · Antwort an Sam** · Vom Hof aus ging es auch!

Jede Antwort führt zum Original. Die Einrückung und **„Antwort an …“** zeigen den Zusammenhang auch auf dem Telefon. Die vom Dienst gelieferten Reaktionen stehen beim jeweiligen Kommentar. Eine öffentliche Frage aus dem Player geht an denselben Bildbeitrag. Hat Lea die betreffende Folie noch nie als Bild gepostet, antwortet der Player auf die Ankündigung und fügt den festen Folienlink ein.

**Zu dieser Folie** zeigt die zugehörigen Zweige. **Ganzer Vortrag** zeigt auch allgemeine Fragen. Beim Öffnen und nach dem Senden wird der öffentliche Verlauf neu geladen. Private Nachrichten bleiben privat. Bei einem Ausfall bleiben die Folien lesbar und der Link zum Original erreichbar. Ein beliebiger Post, der nur dieselbe Webadresse enthält, gehört zu einer eigenen Unterhaltung.

## 4. Sam: „Ich wollte doch nur ein Herz geben.“

Sam öffnet den Folienlink. Unter dem Titel steht **„Zum Vortrag · Gefällt mir · Boosten“**. Sam tippt aufs Herz. Beim ersten Mal erscheint direkt dort das Kontofeld. Sam bestätigt beim eigenen Dienst die Berechtigung für Likes und kehrt zu Folie 17 zurück. Erst die Bestätigung am Vortrag setzt das Like. Ein Verwaltungskonto entsteht dabei nicht.

Mit aktiver Freigabe genügt ein Tippen zum Setzen oder Zurücknehmen, ohne die Seite zu verlassen. Beim Schreiben genügt nach dem Text ein Absenden. Die Verbindung lässt sich trennen. Bietet der Heimdienst keine passende Aktion an, führt ein Link zum Beitrag. Das Öffnen zählt nie als Reaktion.

Das Herz bleibt beim Weiterblättern gleich. Es gibt keine Folienzähler. Sam kann genauso gut direkt in der eigenen App den Hauptbeitrag favorisieren.

## 5. Robin: „Genau hier erklärt sie es im Video.“

Robin wählt auf PeerTube **Ab aktueller Position teilen**. Bei Folie 17 tippt Robin auf **Material vorschlagen**, fügt den Link ein und sieht „An Lea · Folie 17 · PeerTube ab 12:43“. Falls nötig bestätigt Robin das eigene Konto. Die Eingabe steht nach der Rückkehr noch da. **Nur an Lea senden** schließt den Vorgang ab.

Unter **Meine Vorträge → Anfragen** prüft Lea das Ziel und wählt **Verlinken**. Die Folie zeigt **Ab 12:43 ansehen**. Das Video öffnet sich erst beim Tippen auf PeerTube. Für eine eigene Aufzeichnung fügt Lea den Link selbst ein.

## 6. Jo: „Möchtest du meine Fotos zeigen?“

Jo hat Fotos auf Pixelfed veröffentlicht. Derselbe Weg genügt: **Material vorschlagen → Beitragslink einfügen → Nur an Lea senden**. Wer einen Beitrag mit mehreren Fotos anbietet, verlinkt den ganzen Beitrag. Jo braucht keine Erlaubnis, über FediStage zu posten.

Lea sieht Absender und Ziel, öffnet das Original und wählt **Verlinken** oder **Ablehnen**. Nur der angenommene Link erscheint am Vortrag. Jo kann ihn unter **Meine Vorschläge** zurücknehmen, Lea unter **Verwalten** entfernen. Die Fotos bleiben bei Pixelfed.

## Eine Woche später

Lea hat eine Folie eingefügt. Die Suche findet „Polarlicht“ auf v2/18. Sams alter Link öffnet v1/17 mit dem passenden Bild, der Unterhaltung und der Stelle im Video. Likes und Boosts gehören weiterhin zum selben Vortrag.

**Für die erste Textprobe:** Zwei Personen spielen Sam und Lea. Wo müssen sie einen Server suchen, ein zweites Konto anlegen, einen Text erneut tippen oder eine Frage nach der Rückkehr wiederfinden? Genau dort vereinfachen wir. Die [Abnahme](../../specs/fedistage-mvp/SPEC.md) verlangt anschließend einen echten Austausch.

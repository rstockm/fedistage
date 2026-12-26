# Ein Gespräch im Player und im Fediverse

## Purpose

Die Beteiligten verwenden ihr gewohntes Konto und finden die öffentliche Unterhaltung in beiden Ansichten wieder.

## ADDED Requirements

### Requirement: Vortrag und ausgewählte Folie verbinden

**MUST** – Die vortragende Person kann einen öffentlichen Hauptbeitrag mit dem Vortrag verbinden und eine ausgewählte Folie als direkte Bildantwort mit Alternativtext und Festlink veröffentlichen. Erst mit dem Hauptbeitrag werden Gespräch und Reaktionen im Player angeboten. Das Teilen eines Weblinks bleibt unabhängig möglich.

#### Scenario: Folie 17 zeigen

- **WHEN** Lea den Vortrag ankündigt und Folie 17 bewusst als Bild postet
- **THEN** sieht Sam im Heimdienst den Hauptbeitrag und darunter genau die gewählte Folie. Der Rücklink öffnet v1/17. Die übrigen Folien werden nicht gepostet.

### Requirement: Öffentlich in beiden Richtungen antworten

**MUST** – Der Player zeigt den öffentlichen Gesprächsbaum des Ursprungsservers mit Einrückung, direktem Vorgänger, Urheber, Original und verfügbaren Kommentarreaktionen. Eine Antwort aus dem Player geht über das gewählte Heimkonto an den richtigen Beitrag. Der Folienbezug bleibt im Zweig erhalten.

#### Scenario: Gespräch über zwei Server

- **WHEN** Sam unter dem Bild fragt, Lea im Player antwortet, Sam auf Lea und Jo auf Sams erste Frage antwortet
- **THEN** stehen nach dem Aktualisieren alle vier Beiträge genau einmal im Gespräch. Lea und Jo sind direkte Antworten auf Sam, Sams Rückfrage steht unter Lea. Die Originale bestätigen Absender, Eltern und Reaktionen.

#### Scenario: Folie ohne eigenen Bildbeitrag

- **WHEN** Sam im Player eine erste Frage zu einer noch nicht als Bild geteilten Folie absendet
- **THEN** antwortet Sam auf den Hauptbeitrag mit dem sichtbaren Festlink. Die Frage und ihre Antworten bleiben dieser Folie zugeordnet.

#### Scenario: Öffentlichkeitsgrenze

- **WHEN** ein privater Beitrag in den gelieferten Daten vorkommt oder der Dienst den Verlauf nicht bereitstellt
- **THEN** erscheint kein privater Inhalt. Bei fehlendem Verlauf bleibt die Folie mit Hinweis und Link zum Original lesbar.

### Requirement: Reaktionen an Kommentaren und Erwähnungen

**MUST** – Likes und Boosts eines Kommentars werden beim Server dieses Kommentars abgefragt; nicht ermittelbare Werte bleiben ausgeblendet. Antworten füllen die Erwähnungen der beantworteten Person und der Vortragenden sichtbar vor.

#### Scenario: Like an einem fremden Kommentar

- **WHEN** Jo Sams Frage auf Jos eigenem Server ein Like gibt und dieser Server das Like nur an Sams Server meldet
- **THEN** zeigt der Player an Sams Frage die Zahl von Sams Server.

### Requirement: Reaktionen am Vortrag

**MUST** – Likes und Boosts im Player richten sich nur an den Hauptbeitrag. Mit passender aktiver Berechtigung erfordern Setzen und Zurücknehmen jeweils einen Klick ohne externe Navigation und ohne Verwaltungskonto.

#### Scenario: Ein Herz für den Vortrag

- **WHEN** Sam im Player ein Like setzt, weiterblättert und später die Fassung wechselt
- **THEN** bleibt es ein Like am selben Vortrag. Reaktionen auf Bilder und Kommentare verändern die Vortragszahlen nicht. Ein kopierter Link oder geöffneter Dialog zählt nie als Aktion.

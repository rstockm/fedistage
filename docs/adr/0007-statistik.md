# ADR-0007: Reaktionen am Vortrag anzeigen

- Status: Proposed
- Datum: 2026-12-20
- Verantwortlich: Produkt und Datenschutz
- Betroffene Guideline: GUIDELINES.md §§4.1, 5; DATA-GUIDELINES.md §§1–3, 9
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

Sam möchte wissen, wie der ganze Vortrag ankommt. Blättern oder eine neue Fassung ändern den Vortrag nicht.

## Entscheidung

Für den [verbundenen Hauptbeitrag](0010-gespraech.md) übernehmen wir `favourites_count` und `reblogs_count` vom Ursprungsserver. Kommentare zählen wir aus den sichtbaren menschlichen Antworten im gesamten gelieferten Baum, jede URI einmal. Der Hauptbeitrag und die verknüpften Folienbilder zählen nicht als Kommentare.

Likes und Boosts an einzelnen Kommentaren fragt FediStage beim Server des jeweiligen Kommentars ab, denn der Ursprungsserver kennt sie nicht vollständig ([Probe](../proben/gespraech.md)). Die Antwort wird 60 Sekunden zwischengespeichert; ist sie nicht zu ermitteln, bleibt die Zahl ausgeblendet. Die Abfragen sind anonym, zeitlich begrenzt und gehen nur an öffentliche Netzziele. Reaktionen auf Bilder fließen in keine Zahl ein. Keine Folienzähler, Besuchsprofile oder eigene Statistikdatenbank.

## Alternativen

Einzelne Ereignisse selbst mitzuzählen erfordert einen zweiten Datenbestand und die Behandlung von Rücknahmen. Aufrufzahlen können später gesondert beurteilt werden.

## Konsequenzen

Die Zahlen beschreiben den Stand des liefernden Servers. Beim Öffnen eines Gesprächs kontaktiert FediStage die Server der Kommentierenden. Fehlende Werte bleiben unbekannt. Ein kopierter Link ändert keine Zahl.

## Verifikation

Like setzen, blättern und den Folienfilter wechseln. Der Vortragswert bleibt gleich. Ein Like auf eine Antwort verändert ihn nicht.

## Ablösung

Nur bei einem konkreten Bedarf an weitergehender Auswertung neu entscheiden.

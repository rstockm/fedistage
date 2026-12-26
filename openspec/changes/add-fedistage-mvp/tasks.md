# Tasks

Eine [Vorführung](../../../docs/ux/fediverse.md) entscheidet über den MVP. Je Aufgabe genügt ein nachvollziehbarer Nachweis aus den zugehörigen Szenarien. Nur synthetische Inhalte; externe Aktionen erst nach Freigabe von Ziel und Testkonten.

## 1. Das Gespräch zuerst

- [ ] 1.1 Die Geschichte mit zwei Personen als Text durchgehen. Festhalten, wo sie den Server wechseln, erneut tippen oder ihre Fundstelle suchen müssen.
- [x] 1.2 An einem Testbeitrag mit Bildantwort auf zwei unabhängigen Heimservern prüfen: Erscheinen Frage, Antwort, Rückfrage und Reaktionen im öffentlichen Verlauf des Ursprungsservers? Elternbezüge mit den Originalen vergleichen. Bei Lücken zuerst den konkreten Befund klären. [Prüfprotokoll und Skript](../../../docs/proben/gespraech.md) – Erledigt: [Ergebnis](../../../docs/proben/gespraech.md).

## 2. Den Ablauf bauen

- [ ] 2.1 Lokalen Start mit `make setup`, `make demo`, `make dev` und `make check` dokumentieren. Eine zweite Person kann das Beispiel ohne private Zugänge starten und prüfen. – Start und Befehle sind dokumentiert und lokal geprüft; der Versuch durch eine zweite Person steht aus.
- [ ] 2.2 Ein Kontofeld und Rückkehr zur Aufgabe umsetzen. Upload und Reaktion mit aktiver Heimsitzung prüfen; eine Reaktion erzeugt kein Verwaltungskonto. – Umgesetzt und mit simulierten Servern geprüft; die Anmeldung im Browser bei echten Diensten steht aus.
- [x] 2.3 Datei lokal speichern, isoliert aufbereiten und privat prüfen. PDF zuerst, PPTX und ODP über denselben PDF-Weg. Nach Freigabe zwei Vorträge im Profil zeigen. – Erledigt (Tests, `make smoke`).
- [x] 2.4 Dunklen Player, Suche und feste Links mit Bildkarte umsetzen. Nach einer Korrektur führt die Suche zu v2/18, das Zitat weiterhin zu v1/17. Rückzug sperrt beide Fassungen. – Erledigt (Tests, `make smoke`).
- [x] 2.5 Einen Vortragsbeitrag und eine bewusst geteilte Bildantwort verbinden. Sam fragt im Heimdienst, Lea antwortet im Player. Einrückung, Originale, Likes und Boosts nach Neuladen vergleichen. – Erledigt (`make smoke`, echter Lauf).
- [x] 2.6 Ein privates Vorschlagsformular für einen Link bauen. PeerTube ab 12:43 an der Folie und einen Pixelfed-Beitrag am Vortrag anbieten, annehmen und wieder entfernen. – Erledigt (Tests, `make smoke`).

Die [Abnahme](../../../specs/fedistage-mvp/SPEC.md) verbindet diese Aufgaben. [Betriebsfreigabe](../../../docs/betrieb.md) und spätere Erweiterungen sind eigene Arbeitsschritte außerhalb dieses Changes.

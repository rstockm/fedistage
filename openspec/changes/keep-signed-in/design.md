## Entscheidungen

Begründung, Risiken und Alternativen: [ADR-0006](../../../docs/adr/0006-beteiligung.md).

- Eine Middleware erneuert Sitzung, Cookie und Token einmal je Nutzungstag, statt bei jedem Abruf in SQLite zu schreiben.
- Die Dateizeit des Tokens ist die letzte Nutzung. Die Datei enthält die Heimserver-Adresse für den Widerruf.
- Alte Token-Dateien ohne Adresse werden nur lokal gelöscht.

## Ausfallverhalten

Tokens bleiben flüchtig: Nach Neustart oder Deployment bleibt die Anmeldung bestehen, die nächste Aktion fragt die Zustimmung neu an. HTTP 401 wird ebenso behandelt.

## Verifikation

`tests/test_session.py`, `tests/test_fedi.py`, `make check`, `make smoke`.

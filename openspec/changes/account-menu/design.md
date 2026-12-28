## Entscheidungen

- Menü als `details`; wenige Zeilen JavaScript schließen es mit Escape oder Klick daneben.
- Die App reicht das Bild unter `/konto/avatar/` durch: CSP und Styleguide bleiben ohne fremde Bildquellen. Die Adresse stammt nur aus der Sitzung ([ADR-0003](../../../docs/adr/0003-fediverse-anmeldung.md)), Abruf über die SSRF-geschützte `http`-Schicht, nur PNG, JPEG, GIF, WebP bis 2 MiB. Keine Speicherung, Browser-Cache privat.
- „Anmelden“ nutzt die bestehende Anmeldung ohne Schreibrechte und führt zur Seite zurück.

## Ausfallverhalten

Ist das Bild nicht abrufbar, bleiben die Initialen. Vor dem Update angemeldete Sitzungen zeigen Initialen bis zur nächsten Anmeldung.

## Verifikation

`tests/test_header.py`, `make check`, `make smoke`, Sichtprüfung bei 320, 390 und 1440 px.

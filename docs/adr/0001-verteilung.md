# ADR-0001: Gemeinsames GitHub-Repo und plattformunabhängiger Betrieb

- Status: Accepted
- Datum: 2026-12-20
- Verantwortlich: Projektleitung (ausdrückliche Vorgabe zu GitHub, Portabilität und eigener Instanz)
- Betroffene Guideline: GUIDELINES.md §§3, 10, 12; OPERATIONS-GUIDELINES.md §§5–8; Framework-ADR-0002
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

Auf dem 40C3 sollen Menschen gemeinsam entwickeln und die Anwendung anschließend in ihrer eigenen Serverumgebung betreiben können. Wer einen anderen Prozessmanager, Reverse Proxy oder Hostinganbieter nutzt, braucht dafür denselben geprüften Quellstand.

## Entscheidung

GitHub ist das gemeinsame Entwicklungsrepo und die vollständige Quelle für die Installation und alle Updates. Das gilt auch für unsere eigene Instanz. Anwendung, Paketierung, Migrationen, reproduzierbarer Build, Tests, Konfigurationsvorlage und Anleitung werden zusammen versioniert. Die jeweils eigenen Zugangsdaten, Domains und Nutzdaten bleiben beim Betreiber.

Anwendungspakete, Konfiguration, Startkommandos und Migrationen sind plattformneutral. Mehrere Betriebswege verwenden dieselbe Version. Eine nachvollziehbare Anleitung für erfahrene Administratorinnen und Administratoren genügt. Es gibt keinen verpflichtenden Installer, keine projektspezifische Registry und keinen zentralen Update- oder Anmeldedienst.

Unsere eigene Installation läuft als Cloudron Custom App. Hier überträgt die Cloudron CLI direkt den Quellstand und der Server baut das Paket. Dieser Weg erfordert keinen lokalen Docker- oder Compose-Schritt. Cloudron-spezifische Pfade, Addons und Lebenszyklusregeln bleiben in der Paketierung. GitHub erhält keine Betreiberzugänge.

## Alternativen

- Ein ausschließliches Cloudron-Paket schließt andere Serverumgebungen aus.
- Getrennte Anwendungszweige oder private Paketierungsrepos können auseinanderlaufen.
- Ein zentral ausgelöstes Update aller Installationen würde fremde Wartungsfenster und Freigabeentscheidungen übergehen.

## Konsequenzen

Für die eigene Instanz gelten die Cloudron-Vorgaben des Frameworks. Für weitere Zielsysteme erweitern wir dessen Beschränkung auf Cloudron in OPERATIONS-GUIDELINES.md §5.2. Gleichwertige Sicherheits-, Migrations-, Sicherungs- und Rückfallprüfungen gelten überall. Der [Betriebsvertrag](../betrieb.md) und [ADR-0008](0008-betriebswege.md) konkretisieren die vorgeschlagenen Betriebswege.

## Verifikation

Eine zweite Person legt mit der öffentlichen Anleitung eine Instanz auf einer anderen Plattform an. Die erste Instanz bleibt während des Tests unerreichbar. Sie spielt ein Folge-Release ein und prüft Daten, Links, Konfiguration und Rückfall. Weder ein privates Repository noch Dateien aus dem ersten Deployment oder dessen Plattformdienste dürfen erforderlich sein.

## Ablösung

Eine Bindung an eine Plattform oder ein Wechsel der gemeinsamen Quelle erfordert ein Nachfolge-ADR mit geprüftem Migrationsweg für bestehende Betreiber.

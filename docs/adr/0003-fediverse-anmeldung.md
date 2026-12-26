# ADR-0003: Ein Einstieg über das bestehende Fediverse-Konto

- Status: Proposed
- Datum: 2026-12-20
- Verantwortlich: Identität und Sicherheit
- Betroffene Guideline: GUIDELINES.md §§3.2, 8, 11; OPERATIONS-GUIDELINES.md §§1, 3
- Ersetzt: keines
- Ersetzt durch: keines

## Kontext

Die Person kennt ihr Profil. FediStage braucht einen Nachweis, dass sie darüber verfügen darf. Eine bestehende Sitzung beim Heimdienst kann den Weg abkürzen.

## Entscheidung

Im MVP einen Weg gut unterstützen: [OAuth Authorization Code mit PKCE S256](https://docs.joinmastodon.org/spec/oauth/), zuerst auf Mastodon. Ein Feld akzeptiert Handle oder Profillink. Über [WebFinger](https://www.rfc-editor.org/rfc/rfc7033) das persönliche Profil und die zuständige Herkunft prüfen. Nur öffentliche HTTPS-Ziele mit geprüfter Namensauflösung zulassen. Keine Weiterleitung an unbestätigte Ziele.

Erwartetes Profil, Aussteller, Sitzung, einmaligen `state`, exakte Callback-Adresse und internes Rückkehrziel an den Vorgang binden. Mit minimalem Profilrecht die [bestätigte Identität](https://docs.joinmastodon.org/methods/accounts/#verify_credentials) abgleichen. Reine Anmeldetokens anschließend verwerfen und soweit möglich widerrufen. Kein Passwort bei FediStage. Keine stille Umstellung auf ein anderes Konto.

Nur für die Vortragsverwaltung entsteht ein dauerhaftes lokales Konto, gebunden an die geprüfte Identität. Für Vorschläge reicht der Kontonachweis. Der direkte Weg zu einer [Reaktion](0006-beteiligung.md) verbindet Identität und benötigtes Recht in einer Autorisierung.

## Alternativen

[FediDB](../fediverse-praxis.md) zeigt Wege über Direktnachricht und Profilmarker. Diese erhöhen Aufwand und Fehlermöglichkeiten und erteilen keine Rechte für direkte Reaktionen. Erst bei belegtem Bedarf prüfen.

## Konsequenzen

Der MVP unterstützt Dienste mit kompatibler Anmeldung. Andere Dienste bleiben Prüfziele. Eine fehlende Möglichkeit wird direkt erklärt. Lesen und Teilen bleiben offen.

## Verifikation

Ein Profil einfügen, einmal beim Heimdienst bestätigen und zur angefangenen Aufgabe zurückkehren. Bei falschem Konto oder Abbruch entsteht kein Zugriff.

## Ablösung

Neu entscheiden, wenn eine wichtige Zielgruppe den vorhandenen Weg nicht nutzen kann.

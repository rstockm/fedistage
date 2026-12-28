# Styleguide „Graphit“

Verbindlich für alle Ansichten. Quelle der Werte ist `:root` in [`static/app.css`](../static/app.css); Komponenten verwenden nur diese Variablen. Ändert sich eine Regel, ändern sich CSS und dieses Dokument gemeinsam.

## 1. Leitidee

Ein dunkler Saal, in dem die Folie leuchtet.

1. **Graphit statt Schwarz.** Der Grund ist sehr dunkles Grau mit feinem Korn.
2. **Tiefe durch Flächen.** Was man ansieht oder ausfüllt, liegt versenkt (schwarz). Was Inhalte bündelt oder bedient wird, liegt angehoben (heller).
3. **Ein Akzent.** Bernstein markiert Links, Auswahl und Fortschritt, nicht Dekoration.
4. **Die Folie ist das Bunteste auf der Seite.** Die Oberfläche bleibt neutral.

## 2. Flächen

| Ebene | Variable | Wert | Wofür |
|---|---|---|---|
| −1 versenkt | `--well` | `#08080a` | Kopfleiste, Bühne, Eingabefelder, Hinweise, Bildbeitrag, Avatare |
| 0 Grund | `--base` | `#17181b` + Korn | Seite |
| 1 angehoben | `--raised` | `#202125` | Karten, Galerieeinträge |
| 2 Bedienung | `--control` | `#2a2b30` | Sekundärknöpfe, Hover auf Karten |
| 2 Hover | `--control-hover` | `#34353b` | Hover auf Sekundärknöpfen |

- Höchstens eine Karte tief: **keine Karte in einer Karte.** Innerhalb einer Karte gliedern Linien (`--line`) oder eine versenkte Fläche.
- Die Flächen unterscheiden sich nur wenig in der Helligkeit (rund 1,1 : 1). Erkennbar werden sie durch Lichtkante und Schatten (Abschnitt 4); diese gehören immer dazu.
- **Korn** (`static/grain.svg`) liegt nur auf `body`. Nie auf Karten, Folien oder Feldern, nie animiert. Es ist eine Datei, weil die CSP `data:`-Bilder sperrt.

## 3. Ecken

| Variable | Wert | Wofür |
|---|---|---|
| `--r-s` | 8 px | Bilder in Karten und Bühne, kleine Knöpfe in Feldern |
| `--r-m` | 10 px | Knöpfe, Eingabefelder |
| `--r-l` | 12 px | Hinweise, Meldungen, Bildbeitrag (versenkte Blöcke in Karten) |
| `--r-xl` | 16 px | Karten |
| `--r-stage` | 18 px | nur die Bühne |
| `--r-full` | rund | Avatare, Badges |

**Verschachtelung:** Innen ist der Radius kleiner als außen, ungefähr *außen minus Innenabstand* (Galeriekarte 16 px, Abstand 8 px, Bild 8 px). Keine eckigen Elemente, keine Pillen-Knöpfe.

## 4. Kanten, Licht und Schatten

Das Licht kommt von oben.

| Variable | Aufbau | Wofür |
|---|---|---|
| `--edge` | helle Linie 1 px innen oben | Sekundärknöpfe |
| `--lift` | `--edge` + dunkle Haarlinie außen + weicher, weit unten liegender Schatten | Karten |
| `--sink` | innerer Schatten von oben | Eingabefelder |
| `--stage-shadow` | Haarlinie + großer tiefer Schatten | nur die Bühne |

| Kante | Variable | Wofür |
|---|---|---|
| Trennlinie | `--line` (Weiß 8 %) | zwischen Listeneinträgen, Kopf und Fuß |
| Bedienkante | `--line-strong` (Weiß 14 %) | Sekundärknöpfe, Avatare |
| Feldkante | `--line-field` `#6b6d76` | Eingabefelder: mindestens 3 : 1, damit man sie findet |
| Markierung | 2–3 px innen links, Akzent/Grün/Rot | Hinweis, Meldung, Bildbeitrag |

Keine Schatten auf Text, keine farbigen Leuchteffekte, keine zusätzlichen Schattenstufen.

## 5. Farben und Kontrast

| Farbe | Variable | auf `--well` | auf `--base` | auf `--raised` | auf `--control` |
|---|---|---|---|---|---|
| Text `#ececee` | `--ink` | 17,0 | 15,1 | 13,6 | 12,0 |
| Nebentext `#a3a5ad` | `--muted` | 8,1 | 7,2 | 6,5 | 5,8 |
| Akzent `#e3b261` | `--accent` | 10,3 | 9,1 | 8,3 | 7,3 |
| Fehler `#ff9aa6` | `--danger` | 9,9 | 8,8 | 8,0 | 7,0 |
| Erfolg `#7fd0a8` | `--success` | 11,0 | 9,7 | 8,8 | 7,7 |
| Fokus `#8ecbe8` | `--focus` | 11,3 | 10,0 | 9,1 | 8,0 |
| Feldkante `#6b6d76` | `--line-field` | 3,9 | 3,4 | 3,1 | 2,7 (nicht verwenden) |

Dunkel auf Hell: Hauptknopf 15,7 : 1. Weiß auf Gefahrenknopf 9,8 : 1.

- Text mindestens 4,5 : 1, Bedienelemente und Fokus mindestens 3 : 1.
- Kein reines Weiß für Fließtext (nur Hover des Hauptknopfs und Gefahrenknopf).
- Farbe nie als einziges Signal: Auswahl hat zusätzlich `aria-pressed`/`aria-current` und Rand.

## 6. Schrift

Wie bei Fediwings.

| Rolle | Variable | Schrift | Verwendung |
|---|---|---|---|
| Überschriften | `--font-display` | Inter Tight (selbst ausgeliefert, OFL) | h1–h3, Marke, Titel in der Galerie, Avatare |
| Text | `--font-body` | Inter, Avenir, Segoe UI, Helvetica, Arial (vom Gerät) | alles übrige |
| Etikett | `--font-mono` | SF Mono, Consolas, Liberation Mono | `.kicker`, `.badge`: Versalien, gesperrt |

| Stil | Größe | Stärke |
|---|---|---|
| h1 | 1,8–2,6 rem | 700, −0,02 em |
| h2 | 1,15 rem | 650 |
| Text | 1 rem, Zeilenhöhe 1,6 | 400 |
| Knopf | 0,9 rem | 600 |
| Label, Hinweis, Meta | 0,8–0,86 rem | 400–600, `--muted` |
| Kicker | 0,7 rem | 600, Versalien, +0,1 em |

Keine Versalien außer bei Etiketten, keine künstliche Fett- oder Kursivschrift.

## 7. Bedienelemente

**Rangfolge der Knöpfe**

| Klasse | Aussehen | Regel |
|---|---|---|
| `.btn` | hell, dunkle Schrift | die eine Hauptaktion eines Bereichs |
| `.btn.light` | angehoben, helle Schrift | alles andere |
| `.btn.warn` | dunkelrot | unwiderruflich, immer mit Bestätigung davor |
| `[aria-pressed]`, `[aria-current]` | Akzentfläche und -rand | gewählter Zustand |
| `a` | Akzent | Navigation und Verweise |
| Titel als Link (`h2 > a`, `.deck`) | Textfarbe | Überschriften bleiben ruhig |

Ein `button` ohne Klasse sieht wie die Hauptaktion aus, deshalb immer bewusst wählen. In Metazeilen sind Links grau und unterstrichen; nur „Antworten“ trägt den Akzent.

- Trefferfläche mindestens 44 × 44 px.
- Zustände: Hover hellt eine Stufe auf, Fokus ist ein 2 px breiter Ring in `--focus` mit 3 px Abstand. Fokus nie entfernen.
- Felder: Label darüber, Hinweis darunter, Fläche `--well`.
- Übergänge nur für Farben, 0,18 s, und nur ohne `prefers-reduced-motion`.

## 8. Bausteine

| Baustein | Markup | Merkmale |
|---|---|---|
| Karte | `section.card` mit `h2` | Ebene 1, `--r-xl`, `--lift` |
| Bühne | `div.theater` > `figure.stage`, `progress.slide-progress`, `nav.pager` | ein versenkter Block; Blätterknöpfe ohne Fläche |
| Galerie | `ul.grid` > `li` > `a.deck` | der Listeneintrag ist die Karte; Bild im Format 16 : 9 |
| Trefferliste | `ul.hits` > `li.card.hit` | Bild links, Text rechts, darunter am Telefon |
| Gespräch | `ol.thread` > `li.post.indent-N` > `span.avatar` + `div` | Einrückung bis 5, am Telefon ohne Avatar; `.image-post` versenkt |
| Konto in der Kopfleiste | `details.usermenu` > `summary` > `span.userpic` + `span.tip`; `div.menu` | rundes Bild 44 px, sonst Initialen; Hover/Fokus zeigt das Konto, Klick öffnet Name, Konto und „Trennen“. Ohne Anmeldung `a.btn.light` „Anmelden“ |
| Liste in Karte | `ul.links` | Trennlinien, keine Unterkarten |
| Hinweis | `p.notice`, `li.message.success/.error` | versenkt mit Markierung links |
| Etikett | `p.kicker`, `span.badge` | Monospace |

## 9. Aufbau und Abstände

- Breite: `--width` 1120 px; Formulare `section.narrow` 720 px (`.wide` 860 px).
- Abstandsschritte: 4, 8, 12, 14, 18, 24 px. Zwischen Abschnitten 24 px, in Karten 16–26 px.
- Zwei Spalten nur im Player (Gespräch 2 : Angaben 1); unter 860 px einspaltig.
- Ab 320 px Breite kein horizontales Scrollen.

## 10. Eine neue Ansicht bauen

```django
{% extends "base.html" %}{% load i18n %}
{% block content %}
<section class="narrow">
  <p class="kicker">{% trans "Bereich" %}</p>
  <h1>{% trans "Titel" %}</h1>
  <div class="card">
    <h2>{% trans "Abschnitt" %}</h2>
    <label for="x">{% trans "Feld" %}</label>
    <input id="x" name="x">
    <button class="btn" type="submit">{% trans "Hauptaktion" %}</button>
  </div>
</section>
{% endblock %}
```

Prüfliste:

- [ ] Nur vorhandene Klassen und Variablen; neue Werte zuerst hier begründen.
- [ ] Genau eine Hauptaktion je Bereich.
- [ ] Keine Karte in einer Karte.
- [ ] Keine `style`-Attribute (die CSP sperrt sie) und keine fremden Server für Schriften oder Bilder.
- [ ] Tastatur, Fokus, 320 px und 1440 px geprüft; `make check`, `make smoke`, `make screenshots`.

## Offen

Das Logo wird neu gestaltet. Bis dahin steht das bisherige violette Zeichen neben dem Akzent Bernstein.

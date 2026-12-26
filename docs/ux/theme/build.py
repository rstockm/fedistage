"""Erzeugt die beiden Mockup-Seiten: python3 build.py"""

from pathlib import Path

HEADER = """<!doctype html>
<html lang="de" data-texture="korn" data-accent="bernstein">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mockup: {title}</title><link rel="stylesheet" href="theme.css"><script src="mock.js" defer></script>
<style>
.mockbar {{ position: sticky; bottom: 0; z-index: 9; display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 6px; padding: 8px; background: #000000e6; border-top: 1px dashed #ffffff40; font-size: .8rem; color: #a3a5ad }}
.mockbar button, .mockbar a {{ min-height: 34px; padding: 4px 10px; font-size: .8rem }}
</style></head>
<body>
<header class="site"><nav class="bar wrap">
  <a class="brand" data-page="galerie.html" href="galerie.html"><img src="favicon.svg" alt="" width="30" height="30">FediStage</a>
  <form class="search" role="search" onsubmit="return false"><label class="sr" for="q">Folien durchsuchen</label><input id="q" type="search" placeholder="Folien durchsuchen"><button class="btn light">Suchen</button></form>
  <div class="account"><span class="acct">@lea@example.social</span><a class="btn">Meine Vorträge</a></div>
</nav></header>
<main class="wrap">
"""

FOOTER = """</main>
<footer class="site wrap"><p>Ein Vortrag, viele Dienste, ein Gespräch.</p><p>Entwurf mit erfundenen Beispieldaten</p></footer>
<div class="mockbar">
  <span>Struktur</span>
  <button class="btn light" data-set="texture" value="korn">Korn</button>
  <button class="btn light" data-set="texture" value="punkte">Punkte</button>
  <button class="btn light" data-set="texture" value="linien">Linien</button>
  <button class="btn light" data-set="texture" value="ohne">ohne</button>
  <span>Akzent</span>
  <button class="btn light" data-set="accent" value="violett">Violett</button>
  <button class="btn light" data-set="accent" value="bernstein">Bernstein</button>
  <button class="btn light" data-set="accent" value="eis">Eisblau</button>
  <a class="btn light" data-page="{other}" href="{other}">{other_label}</a>
</div>
</body></html>
"""


def post(name, handle, text, likes, indent="", extra="", tag=""):
    return f"""<li class="post {indent} {extra}"><span class="avatar" aria-hidden="true">{name[0]}</span><div>
  <p class="byline"><a href="#">{name}</a><span>{handle}</span></p>{f'<p class="tag">{tag}</p>' if tag else ''}
  <p>{text}</p>
  <div class="meta"><span>♥ {likes}</span><span>⟳ 0</span><a href="#">Folie 17</a><a href="#">Original</a><a class="answer" href="#">Antworten</a></div>
</div></li>"""


PLAYER = f"""
<div class="heading"><div><h1>Licht über dem Hackspace</h1><a class="owner-link" href="#">@lea@example.social</a></div><a class="btn light">Verwalten</a></div>
<div class="theater">
  <figure class="stage"><img src="img/s-17.png" alt="Folie 17: Polarlicht"></figure>
  <div class="progress" aria-hidden="true"><i></i></div>
  <nav class="pager"><a class="btn light">← Zurück</a><strong>17 / 20 · Fassung 1</strong><a class="btn light">Weiter →</a></nav>
</div>
<div class="reactbar"><span>Zum Vortrag</span><button class="btn light" aria-pressed="true">♥ Gefällt mir</button><button class="btn light">⟳ Boosten</button><a href="#">Beitrag öffnen</a></div>
<div class="columns">
  <div class="side">
    <section class="card"><p class="kicker">Lesetext</p><p>Polarlicht<br>Ein grüner Bogen über den Dächern</p></section>
    <section class="card"><h2>Diese Folie teilen</h2><label for="p">Fester Link zu Folie und Fassung</label><input id="p" readonly value="https://fedistage.example/p/4f2a/v/1/s/17/"><div class="actions"><button class="btn light">Link kopieren</button><a class="btn light">Bildbeitrag öffnen</a></div></section>
    <section class="card"><h2>Material</h2><ul class="links"><li><a href="#">video.example · ab 12:43</a><small>von @jo@example.social</small></li></ul><details><summary>Material vorschlagen</summary></details></section>
  </div>
  <section class="discussion card"><h2>Gespräch</h2>
    <p class="counts"><span><b>12</b> Likes</span><span><b>4</b> Boosts</span><span><b>3</b> Kommentare</span></p>
    <div class="toggle"><button class="btn light" aria-pressed="true">Zu dieser Folie (3)</button><button class="btn light">Ganzer Vortrag</button></div>
    <ol class="thread">
      {post("Lea", "@lea@example.social", "Licht über dem Hackspace · 17/20", 0, extra="image-post", tag="Bildbeitrag zur Folie")}
      {post("Sam", "@sam@books.example", "War das wirklich mit bloßem Auge sichtbar?", 1, "indent-1")}
      {post("Lea", "@lea@example.social", "Ja, aber viel blasser. Schau mal ab 12:43.", 2, "indent-2")}
      {post("Sam", "@sam@books.example", "Jetzt sehe ich den Unterschied.", 0, "indent-3")}
    </ol>
    <div class="replyform"><label for="r">Frage oder Kommentar zu dieser Folie</label><textarea id="r" rows="3"></textarea><p class="hint">Wird öffentlich mit deinem Konto gesendet.</p><button class="btn">Öffentlich senden</button></div>
  </section>
</div>
"""

DECKS = [(17, "Licht über dem Hackspace"), (1, "Offene Netze selbst betreiben"), (5, "Was Bibliotheken vom Fediverse lernen"), (9, "Löten für Ungeduldige"), (13, "Karten ohne Konzerne"), (3, "Ein Jahr Reparaturcafé")]
CARDS = "".join(f'<li><a class="deck" data-page="player.html" href="player.html"><img src="img/s-{n:02d}.png" alt=""><strong>{title}</strong><small>@lea@example.social · 20 Folien</small></a></li>' for n, title in DECKS)
GALLERY = f"""<div class="heading"><div><p class="kicker">Neu auf der Bühne</p><h1>Vorträge aus dem Fediverse</h1></div><button class="btn">Hochladen</button></div>
<ul class="grid">{CARDS}</ul>"""

here = Path(__file__).parent
for name, title, body, other, label in [
    ("player.html", "Player", PLAYER, "galerie.html", "→ Galerie"),
    ("galerie.html", "Galerie", GALLERY, "player.html", "→ Player"),
]:
    (here / name).write_text(HEADER.format(title=title) + body + FOOTER.format(other=other, other_label=label), encoding="utf-8")

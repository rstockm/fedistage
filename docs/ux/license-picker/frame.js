/* Mockup: one slide, four elements to switch. The last choice stays in this browser, as it would in the
   account; nothing is sent. */
(() => {
  /* What each side says when it is closed (on) and open (off): headline and explanation. */
  const SIDES = {
    by: { place: "bottom", on: ["Name nennen", "Du stehst immer dabei"], off: ["Ohne Namen", "Dich zu nennen ist freiwillig"] },
    nc: { place: "top", on: ["Nicht kommerziell", "Kein Einsatz für Geschäfte"], off: ["Auch kommerziell", "Jeder Zweck ist erlaubt"] },
    sa: { place: "left", on: ["Gleiche Lizenz", "Gilt auch für Bearbeitungen"], off: ["Beliebige Lizenz", "Frei wählbar für Bearbeitungen"] },
    nd: { place: "right", on: ["Nicht verändern", "Nur im Original weitergeben"], off: ["Verändern erlaubt", "Auch bearbeitet weitergeben"] },
  };
  const $ = (id) => document.getElementById(id);
  const svg = (key) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ELEMENTS[key].glyph}</svg>`;

  $("frame").insertAdjacentHTML("beforeend", Object.entries(SIDES).map(([key, side]) => `
    <label class="fr-side ${side.place}"><input class="lp-radio" type="checkbox" id="s-${key}" value="${key}" aria-describedby="l-${key}">
      <i></i><span class="fr-knob">${svg(key)}<small aria-hidden="true">${ELEMENTS[key].code}</small></span><span class="sr">${ELEMENTS[key].word}</span></label>
    <label class="fr-legend ${side.place}" for="s-${key}" id="l-${key}">
      <strong></strong><span></span></label>`).join(""));

  let has = ["by", "sa"]; // the preset; an empty list means CC0
  let other = ""; // key of a license besides Creative Commons
  let note = "";

  const current = () => LICENSES.find((license) => String(license.has) === String(has));
  /* The preset of the next upload: what this account chose last. */
  const REMEMBERED = "license-mock";
  let preset = false; // the choice shown comes from the last upload
  function remember() {
    try { localStorage.setItem(REMEMBERED, JSON.stringify({ has, other })); } catch { /* private window */ }
  }
  function recall() {
    try {
      const last = JSON.parse(localStorage.getItem(REMEMBERED));
      if (!last || !LICENSES.some((license) => String(license.has) === String(last.has))) return;
      ({ has, other } = last);
      preset = true;
    } catch { /* nothing usable stored */ }
  }

  function toggle(key, on) {
    const before = new Set(has);
    const next = new Set(before);
    note = "";
    if (on) {
      next.add(key);
      const rival = { sa: "nd", nd: "sa" }[key];
      if (next.delete(rival)) note = `„${ELEMENTS[rival].word}“ ist jetzt aus: Beides zusammen geht nicht.`;
      if (key !== "by" && !next.has("by")) { next.add("by"); note = "„Name nennen“ ist jetzt auch an: Es gehört zu jeder anderen Bedingung."; }
    } else {
      next.delete(key);
      if (key === "by" && next.size) { next.clear(); note = "Ohne „Name nennen“ gibt es keine anderen Bedingungen. Sie sind jetzt auch aus."; }
    }
    has = ["by", "nc", "sa", "nd"].filter((element) => next.has(element));
  }

  /* The name on the slide. Creative Commons names consist of parts: new ones push in, in gold that
     turns black (frame.css), removed ones close their gap. Other names are replaced as a whole. */
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const SLIDE = { duration: 380, easing: "cubic-bezier(.3, 0, .1, 1)" };
  let written = "";
  function write(name) {
    const box = $("name");
    if (name === written) return;
    const first = !written;
    const inParts = (text) => text.startsWith("CC");
    const parts = inParts(name) ? name.match(/^CC|0(?= )|[ -][^ -]+/g) : [name];
    const keep = inParts(name) && inParts(written);
    written = name;
    if (!keep) box.replaceChildren();
    box.classList.toggle("parts", inParts(name));
    box.classList.toggle("long", name.length > 20);

    const width = (part) => part.getBoundingClientRect().width;
    const old = new Map([...box.children].map((part) => [part.textContent, part]));
    for (const [text, part] of old) {
      if (parts.includes(text) || part.dataset.leaving) continue;
      if (calm.matches) { part.remove(); continue; }
      part.dataset.leaving = "1";
      const from = width(part);
      for (const running of part.getAnimations()) running.cancel();
      part.animate([{ width: `${from}px` }, { width: 0, opacity: 0 }], { ...SLIDE, fill: "forwards" }).onfinish = () => part.remove();
    }
    let before = null;
    for (const text of parts) {
      let part = old.get(text);
      if (!part || part.dataset.leaving) {
        const from = part ? width(part) : 0; // came back while it was still closing
        const fresh = document.createElement("span");
        fresh.textContent = text;
        if (part) part.replaceWith(fresh);
        else if (before) before.after(fresh);
        else box.prepend(fresh);
        part = fresh;
        if (!first) part.classList.add("new");
        if (!first && keep && !calm.matches) part.animate([{ width: `${from}px` }, { width: `${width(part)}px` }], SLIDE);
      }
      before = part;
    }
  }

  function show() {
    const license = current();
    const others = OTHERS[has.join("-")] || [];
    const pick = others.find((item) => item.id === other);
    const shown = pick || license;
    for (const [key, side] of Object.entries(SIDES)) {
      const on = has.includes(key);
      let [headline, text] = on ? side.on : side.off;
      if (key === "sa" && has.includes("nd")) [headline, text] = ["Gleiche Lizenz", "Entfällt ohne Bearbeitungen"];
      $(`s-${key}`).checked = on;
      const legend = $(`l-${key}`);
      legend.classList.toggle("on", on);
      legend.querySelector("strong").textContent = headline;
      legend.querySelector("span").textContent = text;
    }
    $("spoken").textContent = shown.name;
    write(shown.name);
    $("note").textContent = note || (preset ? "Wie bei deinem letzten Upload." : "");
    const link = pick ? pick.url : DEED + (license.url || `licenses/${license.id.replace("-4.0", "/4.0")}/deed.de`);
    $("says").innerHTML = `${license.text}${pick ? ` <strong>Anders als bei ${license.name}</strong> ${pick.differs}` : ""} <a href="${link}" rel="noopener noreferrer">Lizenz lesen</a>`;
    $("variants").hidden = !others.length;
    $("rows").innerHTML = [{ id: "", name: license.name, made: "Creative Commons, für Folien empfohlen" }, ...others].map((item) => `
      <label class="lp-row fr-row"><input class="lp-radio" type="radio" name="other" value="${item.id}"${item.id === (pick ? other : "") ? " checked" : ""}><span class="lp-mark"></span>
      <span class="lp-name"><strong>${item.name}</strong><small>${item.made}${item.differs ? `. ${item.differs}` : ""}</small></span></label>`).join("");
  }

  document.addEventListener("change", ({ target }) => {
    preset = false;
    if (target.name === "other") {
      other = target.value;
      remember();
      show();
      document.querySelector(`[name="other"][value="${other}"]`).focus(); // the rows are new
      return;
    }
    other = "";
    toggle(target.value, target.checked);
    remember();
    show();
  });
  const wanted = new URLSearchParams(location.search).get("license");
  const start = LICENSES.find((license) => license.id === wanted);
  if (start && start.has) has = start.has;
  else if (wanted === null) recall();
  show();
})();

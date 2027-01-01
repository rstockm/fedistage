/* Mockup: three license pickers that share one choice. Nothing is stored or sent. */
(() => {
  const byId = (id) => LICENSES.find((license) => license.id === id);
  const find = (has) => LICENSES.find((license) => license.has && license.has.join() === has.join());
  const href = (license) => DEED + (license.url || `licenses/${license.id.replace("-4.0", "/4.0")}/deed.de`);
  const icon = (key) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ELEMENTS[key].glyph}</svg>`;
  const disc = (key, on = true) => `<span class="lp-disc${on ? " on" : ""}">${on ? icon(key) : ""}</span>`;
  const words = (license) => license.has === null ? "keine Lizenz" : license.has.map((key) => ELEMENTS[key].word).join(", ") || "keine Bedingungen";

  /* B: every condition closes one side of the slide. */
  const frame = (license) => {
    const has = license.has || [];
    const change = has.find((key) => key === "sa" || key === "nd");
    const side = (place, key) => key
      ? `<i class="lp-side ${place} on${key === "sa" ? " loop" : ""}"></i><span class="lp-pin ${place}">${disc(key)}</span>`
      : `<i class="lp-side ${place}${license.has ? "" : " shut"}"></i>`;
    return `<span class="lp-frame${license.has ? "" : " closed"}" aria-hidden="true"><span class="lp-slide"><b></b><b></b><b></b></span>${
      side("top", change)}${side("right", has.includes("nc") && "nc")}${side("bottom", has.includes("by") && "by")}${side("left")}</span>`;
  };

  let chosen = "";
  let saved = ""; // license the talk was already published with
  const $ = (selector) => document.querySelector(selector);

  /* A: assemble */
  const assembled = (license) => license.has === null
    ? '<p class="lp-empty">Keine Angabe</p>'
    : `<ol class="lp-tokens"><li class="cc"><strong>${license.has.length ? "CC" : "CC0"}</strong><small>${license.has.length ? "Creative Commons" : "Ohne Bedingungen"}</small></li>${
      license.has.map((key) => `<li>${disc(key)}<strong>${ELEMENTS[key].code}</strong><small>${ELEMENTS[key].word}</small></li>`).join("")}</ol>`;
  const fromParts = () => {
    const value = (name) => document.querySelector(`[name="${name}"]:checked`).value;
    if (value("a-free") === "no") return "";
    if (!$("#a-by").checked) return "cc0-1.0";
    return find(["by", $("#a-nc").checked && "nc", value("a-change")].filter(Boolean)).id;
  };

  /* B and C: one radio per license */
  $("#b-tiles").innerHTML = LICENSES.map((license) => `<label class="lp-tile"><input class="lp-radio" type="radio" name="b" value="${license.id}">${
    frame(license)}<strong>${license.name.replace(" 4.0", "").replace(" 1.0", "")}</strong><span class="sr">${words(license)}</span></label>`).join("");
  $("#c-rows").innerHTML = LICENSES.map((license) => `<label class="lp-row"><input class="lp-radio" type="radio" name="c" value="${license.id}"><span class="lp-mark"></span>
    <span class="lp-name"><strong>${license.name}</strong><small>${license.title}</small></span>
    <span class="lp-cells" aria-hidden="true">${Object.keys(ELEMENTS).map((key) => license.has === null ? '<span class="lp-dash"></span>' : disc(key, license.has.includes(key))).join("")}</span>
    <span class="lp-more">${license.text}</span></label>`).join("");
  $("#c-head").innerHTML = Object.values(ELEMENTS).map((element) => `<span><b>${element.code}</b>${element.word}</span>`).join("");

  const ORDER = (id) => LICENSES.indexOf(byId(id));
  function show() {
    const license = byId(chosen);
    $("#a-result").innerHTML = assembled(license);
    const free = license.has !== null;
    document.querySelector(`[name="a-free"][value="${free ? "yes" : "no"}"]`).checked = true;
    $("#a-parts").disabled = !free;
    if (free) {
      const by = license.has.includes("by");
      $("#a-by").checked = by;
      $("#a-rest").disabled = !by;
      $("#a-nc").checked = license.has.includes("nc");
      const change = license.has.find((key) => key === "sa" || key === "nd") || "";
      document.querySelector(`[name="a-change"][value="${change}"]`).checked = true;
    }
    for (const name of ["b", "c"]) document.querySelector(`[name="${name}"][value="${chosen}"]`).checked = true;
    $("#b-legend").innerHTML = (license.has || []).map((key) => `<li>${disc(key)}${ELEMENTS[key].word}</li>`).join("") || `<li>${free ? "Keine Bedingungen" : "Keine Lizenz"}</li>`;
    for (const box of document.querySelectorAll("[data-says]")) {
      box.innerHTML = `<strong>${license.name}</strong> ${license.text}${free ? ` <a href="${href(license)}" rel="noopener noreferrer">Lizenz lesen</a>` : ""}`;
    }
    for (const box of document.querySelectorAll("[data-narrower]")) {
      box.hidden = !saved || chosen === saved;
      box.textContent = saved ? `Wer die Folien schon unter ${byId(saved).name} bekommen hat, darf sie weiter so nutzen.` : "";
    }
    $("#player-license").innerHTML = free
      ? `<a class="lp-line" rel="license noopener noreferrer" href="${href(license)}"><span class="lp-stack" aria-hidden="true">${license.has.map((key) => disc(key)).join("")}</span><span>${license.name}</span></a><small>${license.text}</small>`
      : '<span class="lp-line">Keine Lizenz angegeben</span><small>Zum Weiterverwenden bitte nachfragen.</small>';
  }

  document.addEventListener("change", (event) => {
    const { name, value } = event.target;
    if (name === "state") { saved = value; chosen = value; }
    else if (name === "b" || name === "c") chosen = value;
    else if (name.startsWith("a-")) chosen = name === "a-free" && value === "yes" ? "by-4.0" : fromParts();
    else return;
    show();
  });
  for (const box of document.querySelectorAll("[data-icon]")) box.innerHTML = icon(box.dataset.icon);
  const wanted = new URLSearchParams(location.search).get("license");
  chosen = LICENSES.some((license) => license.id === wanted) ? wanted : "by-sa-4.0";
  show();
})();

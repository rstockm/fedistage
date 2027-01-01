"use strict";

// License picker: one slide, four sides to switch, one per element of the license.
// Progressive enhancement: the list stays the value that is posted.
(() => {
  const root = document.querySelector("[data-license]");
  if (!root) return;
  const find = (selector) => root.querySelector(selector);
  const text = root.dataset;
  const list = find("select");
  const switches = new Map([...root.querySelectorAll(".frame-side input")].map((input) => [input.value, input]));
  const ORDER = [...switches.keys()];
  const RIVALS = { sa: "nd", nd: "sa" };
  const elements = (option) => option.dataset.elements.split(" ").filter(Boolean);
  const same = (option) => [...list.options].filter((other) => other.value && other.dataset.elements === option.dataset.elements);
  const legend = (key) => find(`#license-${key}-means`);
  const note = (template, key) => template.replace("{name}", legend(key).dataset.on);

  // The elements after one switch, and what else had to change.
  function toggle(key, on) {
    const chosen = list.selectedOptions[0];
    const next = new Set(chosen.value ? elements(chosen) : []);
    let explained = "";
    if (on) {
      next.add(key);
      if (next.delete(RIVALS[key])) explained = note(text.rivals, RIVALS[key]);
      if (key !== "by" && !next.has("by")) {
        next.add("by");
        explained = note(text.needs, "by");
      }
    } else {
      next.delete(key);
      if (key === "by") {
        explained = next.size ? note(text.alone, "by") : text.free;
        next.clear();
      }
    }
    const wanted = ORDER.filter((element) => next.has(element)).join(" ");
    list.value = [...list.options].find((option) => option.value && option.dataset.elements === wanted).value;
    return explained;
  }

  // The name on the slide. Creative Commons names consist of parts: new ones push in, in gold that
  // turns black (license.css), removed ones close their gap. Other names are replaced as a whole.
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const SLIDE = { duration: 380, easing: "cubic-bezier(.3, 0, .1, 1)" };
  const box = find("[data-written]");
  let written = "";
  function write(name) {
    if (name === written) return;
    const first = !written;
    const inParts = (value) => /^CC[0 ]/.test(value);
    const parts = inParts(name) ? name.match(/^CC|0(?= )|[ -][^ -]+/g) : [name];
    const keep = inParts(name) && inParts(written);
    written = name;
    if (!keep) box.replaceChildren();
    box.classList.toggle("parts", inParts(name));
    box.classList.toggle("long", name.length > 20);

    const width = (part) => part.getBoundingClientRect().width;
    const old = new Map([...box.children].map((part) => [part.textContent, part]));
    for (const [value, part] of old) {
      if (parts.includes(value) || part.dataset.leaving) continue;
      if (calm.matches) {
        part.remove();
        continue;
      }
      part.dataset.leaving = "1";
      const from = width(part);
      for (const running of part.getAnimations()) running.cancel();
      part.animate([{ width: `${from}px` }, { width: 0, opacity: 0 }], { ...SLIDE, fill: "forwards" }).onfinish = () => part.remove();
    }
    let before = null;
    for (const value of parts) {
      let part = old.get(value);
      if (!part || part.dataset.leaving) {
        const from = part ? width(part) : 0; // came back while it was still closing
        const fresh = document.createElement("span");
        fresh.textContent = value;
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

  function showOthers(chosen) {
    const others = find("[data-others]");
    const rows = others.querySelector("div");
    const choices = chosen.value ? same(chosen) : [];
    others.hidden = choices.length < 2;
    if (rows.dataset.for !== choices.map((option) => option.value).join()) {
      rows.dataset.for = choices.map((option) => option.value).join();
      rows.replaceChildren(
        ...choices.map((option) => {
          const row = document.createElement("label");
          const radio = Object.assign(document.createElement("input"), { type: "radio", name: "license_variant", value: option.value });
          const name = Object.assign(document.createElement("strong"), { textContent: option.dataset.name });
          const about = [option.dataset.about || others.dataset.about, option.dataset.differs].filter(Boolean).join(" ");
          const words = document.createElement("span");
          words.append(name, Object.assign(document.createElement("small"), { textContent: about }));
          row.append(radio, words);
          return row;
        }),
      );
    }
    for (const radio of rows.querySelectorAll("input")) radio.checked = radio.value === list.value;
  }

  function show(explained = "") {
    const chosen = list.selectedOptions[0];
    const has = chosen.value ? elements(chosen) : null; // null: none chosen yet
    for (const [key, input] of switches) {
      const on = Boolean(has && has.includes(key));
      const means = legend(key);
      const moot = key === "sa" && has && has.includes("nd");
      input.checked = on;
      means.classList.toggle("on", on);
      means.querySelector("strong").textContent = on || moot || !has ? means.dataset.on : means.dataset.off;
      means.querySelector("span").textContent = !has ? "" : moot ? text.moot : on ? means.dataset.onText : means.dataset.offText;
    }
    const name = chosen.value ? chosen.dataset.name : text.unset;
    find(".frame").classList.toggle("unset", !has);
    if (find("[data-spoken]").textContent !== name) find("[data-spoken]").textContent = name;
    write(name);
    find("[data-note]").textContent = explained;

    const says = find("[data-says]");
    says.hidden = !has;
    if (has) {
      const [sentence, difference] = says.querySelectorAll("span");
      const differs = says.querySelector("[data-differs]");
      sentence.textContent = chosen.dataset.text;
      difference.textContent = chosen.dataset.differs;
      differs.textContent = chosen.dataset.differs ? differs.dataset.text.replace("{name}", same(chosen)[0].dataset.name) : "";
      says.querySelector("a").href = chosen.dataset.url;
    }
    showOthers(chosen);
    const was = find("[data-was]");
    if (was) was.hidden = list.value === was.dataset.was;
    for (const confirmed of document.querySelectorAll("[data-license-name]")) if (has) confirmed.textContent = name;
  }

  root.addEventListener("change", ({ target }) => {
    let explained = "";
    if (switches.has(target.value)) explained = toggle(target.value, target.checked);
    else if (target.name === "license_variant") list.value = target.value;
    const again = find("[data-again]");
    if (again) again.hidden = true;
    show(explained);
  });
  find("[data-license-list]").hidden = true;
  find("[data-license-frame]").hidden = false;
  show();
  // The browser restores the list after this script when somebody comes back to the page.
  addEventListener("pageshow", () => show());
})();

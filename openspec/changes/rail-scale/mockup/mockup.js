"use strict";
// Click model of the page rail with many talks. Stage 1 repeats static/app.js in short; stages 2 and 3 are the proposal.

const LINE = 8; // pitch of one row of cards at full size, and the room between groups, as today
const SPACE = 16;
const LEGIBLE = 3; // below this pitch the marks run together: heat strip
const NAME = 18; // height of a name
const GEAR = 24; // pitch of the names in second gear
const TOP = 28; // "to the top"

const params = new URLSearchParams(location.search);
const amount = Number(params.get("n") ?? 5000);
const by = params.get("by") ?? "jahr";

// --- Made-up talks, always the same ones ---
let seed = 7;
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const pick = (list) => list[Math.floor(random() * list.length)];
const FIRST = "Ada Alan Amira Bea Boris Carla Cem Dana Deniz Edda Emil Fatma Finn Grete Hannes Ida Ivo Jana Jonas Kira Lars Lena Malik Mira Nils Noor Olga Pavel Quint Rosa Samir Svea Tarek Tilda Ute Viktor Wanda Yasin Yuki Zora".split(" ");
const LAST = "Adler Bach Conrad Demir Ernst Falk Gross Haas Jansen Kaya Lang Moser Novak Otto Peters Roth Sander Thiel Vogt Winter".split(" ");
const TOPICS = ["Offene Netze", "Digitale Lehre", "Freie Software", "Bibliotheken", "Podcasts", "Barrierefreiheit", "Offene Daten", "Archive", "Fediverse", "Datenschutz", "Karten", "Schule und Netz"];
const FORMS = ["Ein Überblick", "Was wir gelernt haben", "Zehn Thesen", "Aus der Praxis", "Für den Einstieg", "Ein Werkstattbericht", "Fragen und Antworten"];
const talks = Array.from({ length: amount }, (_, index) => ({
  title: `${pick(TOPICS)}: ${pick(FORMS)}`,
  year: 2026 - Math.floor(24 * random() ** 1.7),
  person: `@${FIRST[Math.floor(FIRST.length * ((index * 13 % 7 < 3 ? .35 : 0) + random() ** 2 * .6))]}.${LAST[Math.floor(LAST.length * random() ** 2.6)]}`.toLowerCase(),
  event: `${pick(["Barcamp", "Fachtag", "Konferenz", "Meetup", "Sommerschule", "Netztag"])} ${pick(["Berlin", "Bremen", "Dresden", "Essen", "Göttingen", "Halle", "Jena", "Kassel", "Köln", "Leipzig", "Mainz", "Ulm"])} ${2026 - Math.floor(9 * random())}`,
  tone: 1 + (index * 7) % 5,
}));
talks.sort((a, b) => b.year - a.year);
const key = { jahr: "year", person: "person", veranstaltung: "event" }[by];
const sorted = new Map();
for (const talk of talks) sorted.set(talk[key], [...(sorted.get(talk[key]) ?? []), talk]);
const entries = [...sorted];
if (by === "person") entries.sort(([a], [b]) => a.localeCompare(b));

const make = (tag, name, parent, text = "") => {
  const element = document.createElement(tag);
  element.className = name;
  element.textContent = text;
  parent?.append(element);
  return element;
};
const list = document.querySelector(".grid");
const groups = entries.map(([name, members], index) => {
  const head = make("li", "group", list);
  head.id = `g-${index + 1}`;
  make("h2", "", head, String(name));
  make("span", "kicker", head, `${members.length} ${members.length === 1 ? "Vortrag" : "Vorträge"}`);
  const cards = members.map((talk) => {
    const card = make("li", "talk", list);
    const deck = make("span", "deck", card);
    make("span", `cover-dummy tone-${talk.tone}`, deck);
    make("strong", "", deck, talk.title);
    make("small", "", card, `${talk.year} · ${talk.person}`);
    make("span", "pile", card);
    return card;
  });
  return { name: String(name), head, cards, talks: members };
});
for (const [name, options, chosen] of [
  ["n", [[120, "120"], [1000, "1.000"], [5000, "5.000"]], String(amount)],
  ["by", [["jahr", "Jahre"], ["veranstaltung", "Veranstaltungen"], ["person", "Personen"]], by],
]) {
  const nav = document.querySelector(`[data-pick="${name}"]`);
  for (const [value, label] of options) {
    const link = make("a", "", nav, label);
    link.href = `?${new URLSearchParams({ n: amount, by, [name]: value })}`;
    if (String(value) === chosen) link.setAttribute("aria-current", "true");
  }
}

// The heading of the current group, as today.
const stuck = make("div", "stuck group", document.querySelector("main"));
stuck.hidden = true;

// --- Rail ---
const rail = document.querySelector(".rail");
const heat = document.createElement("canvas");
heat.className = "rail-heat";
const here = make("span", "rail-here");
const aim = make("span", "rail-aim");
const line = make("span", "rail-line");
const target = make("span", "rail-target");
const titled = make("span", "", target);
const grouped = make("b", "", target);
const names = make("div", "rail-list");
const wedge = document.createElementNS("http://www.w3.org/2000/svg", "svg");
wedge.setAttribute("class", "rail-wedge");
const shape = wedge.appendChild(document.createElementNS("http://www.w3.org/2000/svg", "path"));
const up = make("a", "rail-top");
up.href = "#top";
make("span", "rail-name", up, "Nach oben");
up.insertAdjacentHTML("beforeend", '<svg viewBox="0 0 12 12" width="12" height="12" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M2 1h8M6 11V4M3 7l3-3 3 3"/></svg>');
for (const group of groups) {
  group.link = make("a", "rail-group");
  group.link.href = `#${group.head.id}`;
  group.label = make("span", "rail-name", group.link, group.name);
}

let stage = 1; // 1 marks, 2 heat strip, 3 heat strip and second gear
let rows = []; // every row of cards: where it lies on the page and on the rail
let height = 0;
let offset = 0; // of the names in second gear
const last = (items, test) => { // binary search: the last item that passes
  let low = 0;
  let high = items.length - 1;
  while (low < high) {
    const middle = (low + high + 1) >> 1;
    if (test(items[middle])) low = middle; else high = middle - 1;
  }
  return items[low];
};

const layout = () => {
  // Read once; scrolling then only compares numbers.
  const origin = list.getBoundingClientRect().top + window.scrollY;
  rows = [];
  for (const [index, group] of groups.entries()) {
    group.index = index;
    group.page = origin + group.head.offsetTop;
    group.rows = [];
    let top = -1;
    for (const [nth, card] of group.cards.entries()) {
      if (card.offsetTop !== top) {
        top = card.offsetTop;
        group.rows.push({ group, page: origin + top, first: nth, count: 0 });
      }
      group.rows.at(-1).count += 1;
    }
    rows.push(...group.rows);
  }
  const columns = Math.max(...rows.map((row) => row.count));
  const room = window.innerHeight - 120;
  const scale = Math.min(1, room / (rows.length * LINE + groups.length * SPACE));
  stage = LINE * scale >= LEGIBLE ? 1 : groups.length * NAME <= room ? 2 : 3;

  // Marks: length says how many. Heat: brightness says it, so length is free to give every group its room.
  const base = stage === 2 ? NAME : 0;
  const roots = groups.reduce((sum, group) => sum + Math.sqrt(group.rows.length), 0);
  let y = 0;
  for (const group of groups) {
    group.top = y;
    group.height = stage === 1
      ? (group.rows.length * LINE + SPACE) * scale
      : base + (room - base * groups.length) * Math.sqrt(group.rows.length) / roots;
    const pad = stage === 1 ? SPACE * scale / 2 : 0;
    group.rows.forEach((row, nth) => {
      row.height = (group.height - 2 * pad) / group.rows.length;
      row.top = y + pad + nth * row.height;
    });
    y += group.height;
  }
  height = y;

  rail.hidden = document.documentElement.scrollHeight < window.innerHeight * 4;
  rail.style.height = `${TOP + height}px`;
  rail.style.setProperty("--cells", `${columns * 6 - 2}px`);
  rail.classList.toggle("geared", stage === 3);
  const links = groups.map((group) => group.link);
  names.replaceChildren(...(stage === 3 ? links : []));
  rail.replaceChildren(up, ...(stage === 3 ? [names, wedge] : links), ...(stage === 1 ? [] : [heat, here, aim, line, target]));
  for (const group of groups) {
    group.link.classList.remove("thin");
    group.link.style.top = `${stage === 3 ? 0 : TOP + group.top}px`;
    group.link.style.height = stage === 3 ? "" : `${group.height}px`;
    group.label.style.top = stage === 3 ? "" : `${group.height / 2 - 9}px`;
    for (const cell of group.link.querySelectorAll(".rail-cell")) cell.remove();
  }
  if (stage === 1) marks(columns, scale); else paint(columns);
  const widest = Math.max(...groups.filter((group) => !group.link.classList.contains("thin")).map((group) => group.label.scrollWidth), 70);
  rail.style.setProperty("--open", `${Math.min(widest, 320) + columns * 6 - 2 + (stage === 3 ? 62 : 38)}px`);
  document.querySelector("[data-stage]").textContent = `${amount.toLocaleString("de")} Vorträge, ${groups.length} Gruppen, ${rows.length} Zeilen → Stufe ${stage}: ${["Striche wie heute", "Heatmap-Leiste, alle Namen passen", "Heatmap-Leiste mit zweitem Gang"][stage - 1]}`;
  update();
};

const marks = (columns, scale) => {
  const mark = Math.max(1.5, Math.min(3, LINE * scale * .45));
  for (const row of rows) {
    row.cells = Array.from({ length: row.count }, (_, column) => {
      const cell = make("span", "rail-cell", row.group.link);
      cell.style.right = `calc(var(--inset) + ${(columns - 1 - column) * 6}px)`;
      cell.style.top = `${row.top - row.group.top + (row.height - mark) / 2}px`;
      cell.style.height = `${mark}px`;
      return cell;
    });
  }
  const tight = groups.some((group) => group.height < NAME);
  const taken = [];
  for (const group of [...groups].sort((a, b) => b.cards.length - a.cards.length)) {
    const at = group.top + group.height / 2;
    const free = !tight || (group.cards.length > 1 && taken.every((other) => Math.abs(other - at) >= 20));
    group.link.classList.toggle("thin", !free);
    if (free) taken.push(at);
  }
};

// One line of 2px every 3px. Its brightness: how many talks lie on this stretch.
const paint = (columns) => {
  const width = columns * 6 - 2;
  const sharp = window.devicePixelRatio;
  heat.width = width * sharp;
  heat.height = Math.round(height * sharp);
  heat.style.height = `${height}px`;
  const bins = new Float64Array(Math.floor(height / 3));
  for (const group of groups) {
    const from = group.top / 3;
    const to = (group.top + group.height) / 3;
    for (let bin = Math.floor(from); bin < Math.min(bins.length, to); bin += 1) {
      bins[bin] += group.cards.length * (Math.min(to, bin + 1) - Math.max(from, bin)) / (to - from);
    }
  }
  const most = Math.max(...bins);
  const context = heat.getContext("2d");
  context.scale(sharp, sharp);
  context.fillStyle = getComputedStyle(rail).getPropertyValue("--muted");
  const starts = new Set(stage === 2 ? groups.slice(1).map((group) => Math.round(group.top / 3)) : []);
  bins.forEach((value, bin) => {
    if (starts.has(bin)) return; // a missing line tells the groups apart
    context.globalAlpha = .2 + .8 * (value / most) ** 1.4;
    context.fillRect(0, bin * 3, width, 2);
  });
};

// Page to rail and back. Both run row by row, so the place on the strip is exact within a group too.
const onRail = (page) => {
  const row = last(rows, (each) => each.page <= page);
  const next = rows[rows.indexOf(row) + 1]?.page ?? row.page + 400;
  return row.top + row.height * Math.max(0, Math.min(1, (page - row.page) / (next - row.page)));
};
const rowAt = (y) => last(rows, (row) => row.top <= y + .01);
const update = () => {
  const top = window.scrollY;
  const now = last(groups, (group) => group.page <= top + Math.min(window.innerHeight * .4, 120));
  for (const other of rail.querySelectorAll("[aria-current]")) other.removeAttribute("aria-current");
  now.link.setAttribute("aria-current", "location");
  rail.classList.toggle("away", top > window.innerHeight * .8);
  if (stage === 1) {
    for (const row of rows) {
      const seen = row.page + 200 > top && row.page + 100 < top + window.innerHeight;
      for (const cell of row.cells) cell.classList.toggle("in", seen);
    }
  } else {
    const from = onRail(top + 68);
    const tall = Math.max(4, onRail(top + window.innerHeight) - from);
    here.style.top = `${TOP + Math.min(height - tall, from)}px`;
    here.style.height = `${tall}px`;
  }
  const passed = groups[0].page <= top + 8;
  stuck.hidden = !passed;
  if (!passed) return;
  const head = last(groups, (group) => group.page <= top + 8.5);
  if (stuck.dataset.name !== head.name) {
    stuck.replaceChildren(...[...head.head.children].map((child) => child.cloneNode(true)));
    stuck.dataset.name = head.name;
  }
  const box = list.getBoundingClientRect();
  stuck.style.left = `${box.left - 12}px`;
  stuck.style.width = `${box.width + 24}px`;
  stuck.style.translate = `0 ${Math.min(0, (groups[head.index + 1]?.page ?? Infinity) - top - 8 - stuck.offsetHeight)}px`;
};

// Second gear: the name of the place aimed at always lies beside the pointer, its neighbours around it.
const shift = (value) => {
  offset = Math.max(Math.min(0, height - groups.length * GEAR), Math.min(0, value));
  for (const group of groups) group.link.style.top = `${offset + group.index * GEAR}px`;
  const first = groups[Math.max(0, Math.floor(-offset / GEAR))];
  const final = groups[Math.min(groups.length - 1, Math.floor((height - offset) / GEAR))];
  shape.setAttribute("d", `M0 0 L24 ${first.top} V${final.top + final.height} L0 ${height} Z`);
};
const point = (y) => {
  const place = Math.max(0, Math.min(height - .1, y));
  const row = rowAt(place);
  const { group } = row;
  const nth = Math.max(0, Math.min(row.count - 1, Math.floor((place - row.top) / row.height * row.count)));
  let at = place;
  if (stage === 3) {
    const share = Math.min(.999, (place - group.top) / group.height);
    shift(place - (group.index + share) * GEAR);
    at = offset + (group.index + .5) * GEAR; // at the ends the list stops, and the name leaves the pointer
  }
  for (const other of rail.querySelectorAll(".aimed")) other.classList.remove("aimed");
  group.link.classList.add("aimed");
  line.style.top = `${TOP + place}px`;
  target.style.top = `${TOP + at - 9}px`;
  titled.textContent = group.talks[row.first + nth].title;
  grouped.textContent = stage === 3 ? "" : group.name;
  for (const other of groups) other.link.classList.toggle("covered", stage === 2 && Math.abs(other.top + other.height / 2 - place) < 21);
  return row;
};

let announced = null; // a click takes this row: click events round to whole pixels, moves do not
aim.addEventListener("pointermove", (event) => {
  rail.classList.add("aiming");
  announced = point(event.clientY - aim.getBoundingClientRect().top);
});
aim.addEventListener("pointerleave", () => {
  rail.classList.remove("aiming");
  for (const other of rail.querySelectorAll(".aimed, .covered")) other.classList.remove("aimed", "covered");
});
aim.addEventListener("click", (event) => {
  const row = announced ?? point(event.clientY - aim.getBoundingClientRect().top);
  window.scrollTo(0, row === row.group.rows[0] ? row.group.page - 8 : row.page - 68);
});
names.addEventListener("wheel", (event) => { // the list, not the page
  event.preventDefault();
  shift(offset - event.deltaY);
}, { passive: false });
let waiting = 0;
rail.addEventListener("pointerenter", (event) => {
  window.clearTimeout(waiting);
  if (stage === 3) point(event.clientY - rail.getBoundingClientRect().top - TOP);
  waiting = window.setTimeout(() => rail.classList.add("open"), 120);
});
rail.addEventListener("pointerleave", () => {
  window.clearTimeout(waiting);
  waiting = window.setTimeout(() => rail.classList.remove("open"), 200);
});
window.addEventListener("scroll", update, { passive: true });
window.addEventListener("resize", layout);
document.fonts.ready.then(layout);

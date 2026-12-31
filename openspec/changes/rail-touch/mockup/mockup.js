"use strict";
// Click model of the page rail by touch. One gesture: along the edge fast, over the names exact.
const PITCH = 44; // a name is a full target
const params = new URLSearchParams(location.search);
const amount = Number(params.get("n") ?? 1000);
const by = params.get("by") ?? "jahr";

let seed = 7;
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const pick = (list) => list[Math.floor(random() * list.length)];
const FIRST = "Ada Alan Amira Bea Boris Carla Cem Dana Deniz Edda Emil Fatma Finn Grete Hannes Ida Ivo Jana Jonas Kira Lars Lena Malik Mira Nils Noor Olga Pavel Quint Rosa Samir Svea Tarek Tilda Ute Viktor Wanda Yasin Yuki Zora".split(" ");
const LAST = "Adler Bach Conrad Demir Ernst Falk Gross Haas Jansen Kaya Lang Moser".split(" ");
const TOPICS = ["Offene Netze", "Digitale Lehre", "Freie Software", "Bibliotheken", "Podcasts", "Barrierefreiheit", "Offene Daten", "Archive", "Fediverse", "Datenschutz"];
const FORMS = ["Ein Überblick", "Was wir gelernt haben", "Zehn Thesen", "Aus der Praxis", "Für den Einstieg", "Ein Werkstattbericht"];
const talks = Array.from({ length: amount }, (_, index) => ({
  title: `${pick(TOPICS)}: ${pick(FORMS)}`,
  year: 2026 - Math.floor(24 * random() ** 1.7),
  person: `@${FIRST[Math.floor(FIRST.length * random() ** 1.3)]}.${LAST[Math.floor(LAST.length * random() ** 2.4)]}`.toLowerCase(),
  tone: 1 + (index * 7) % 5,
}));
talks.sort((a, b) => b.year - a.year);
const sorted = new Map();
for (const talk of talks) {
  const name = String(by === "person" ? talk.person : talk.year);
  if (!sorted.has(name)) sorted.set(name, []);
  sorted.get(name).push(talk);
}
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
const names = document.querySelector(".touch-names");
const inner = names.firstElementChild;
const groups = entries.map(([name, members], index) => {
  const head = make("li", "group", list);
  head.id = `g-${index + 1}`;
  make("h2", "", head, name);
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
  const link = make("a", "", inner);
  link.href = `#${head.id}`;
  make("span", "", link, name);
  return { index, name, head, cards, link, hint: make("small", "", link) };
});
const stuck = make("div", "stuck group", document.querySelector("main"));
stuck.hidden = true;

const rail = document.querySelector(".touchrail");
const grip = document.querySelector(".touch-grip");
const strip = document.querySelector(".touch-strip");
const heat = strip.querySelector("canvas");
const here = strip.querySelector(".touch-here");
const line = strip.querySelector(".touch-line");
let rows = [];
let height = 0;
let offset = 0;
let aimed = null; // { group, row }: where letting go leads
const last = (items, passes) => {
  let low = 0;
  let high = items.length - 1;
  while (low < high) {
    const middle = Math.ceil((low + high) / 2);
    if (passes(items[middle])) low = middle; else high = middle - 1;
  }
  return items[low];
};

const layout = () => {
  height = strip.clientHeight;
  const origin = list.getBoundingClientRect().top + scrollY;
  const roots = groups.reduce((sum, group) => sum + Math.sqrt(group.cards.length), 0);
  rows = [];
  let y = 0;
  for (const group of groups) {
    group.page = origin + group.head.offsetTop;
    group.top = y;
    group.height = height * Math.sqrt(group.cards.length) / roots;
    group.cards.forEach((card, nth) => rows.push({
      group, card, nth, index: rows.length, page: origin + card.offsetTop,
      top: y + nth * group.height / group.cards.length, height: group.height / group.cards.length,
    }));
    y += group.height;
  }
  const sharp = devicePixelRatio;
  heat.width = 22 * sharp;
  heat.height = height * sharp;
  heat.style.height = `${height}px`;
  const bins = new Array(Math.floor(height / 3)).fill(0);
  for (const group of groups) {
    const from = group.top / 3;
    const to = from + group.height / 3;
    for (let bin = Math.floor(from); bin < Math.min(bins.length, to); bin += 1) {
      bins[bin] += group.cards.length * (Math.min(to, bin + 1) - Math.max(from, bin)) / (to - from);
    }
  }
  const gaps = new Set(groups.length * 18 < height ? groups.slice(1).map((group) => Math.round(group.top / 3)) : []);
  const context = heat.getContext("2d");
  context.scale(sharp, sharp);
  context.fillStyle = getComputedStyle(heat).color;
  const most = Math.max(...bins);
  bins.forEach((value, bin) => {
    if (gaps.has(bin)) return;
    context.globalAlpha = .2 + .8 * (value / most) ** 1.4;
    context.fillRect(0, bin * 3, 22, 2);
  });
  update();
};

const place = () => { // of the upper edge of the window on the strip
  const row = last(rows, (each) => each.page <= scrollY + 60);
  const next = rows[row.index + 1]?.page ?? row.page + 300;
  return row.top + row.height * Math.max(0, Math.min(1, (scrollY + 60 - row.page) / (next - row.page)));
};
const update = () => {
  const y = place();
  here.style.top = `${Math.min(height - 4, y)}px`;
  if (!rail.classList.contains("dragging")) grip.style.translate = `0 ${strip.offsetTop + Math.max(0, Math.min(height, y)) - 28 + 0}px`;
  const now = last(groups, (group) => group.page <= scrollY + 8.5);
  for (const other of inner.querySelectorAll("[aria-current]")) other.removeAttribute("aria-current");
  now.link.setAttribute("aria-current", "location");
  stuck.hidden = groups[0].page > scrollY + 8;
  if (stuck.hidden) return;
  if (stuck.dataset.name !== now.name) {
    stuck.replaceChildren(...[...now.head.children].map((child) => child.cloneNode(true)));
    stuck.dataset.name = now.name;
  }
  const box = list.getBoundingClientRect();
  stuck.style.left = `${box.left - 12}px`;
  stuck.style.width = `${box.width + 24}px`;
  stuck.style.translate = `0 ${Math.min(0, (groups[now.index + 1]?.page ?? Infinity) - scrollY - 8 - stuck.offsetHeight)}px`;
};

let fading = 0;
const show = (open) => {
  rail.classList.toggle("open", open);
  grip.setAttribute("aria-expanded", open);
  if (!open) rail.classList.remove("dragging", "still");
  moving();
};
const moving = () => {
  rail.classList.add("moving");
  clearTimeout(fading);
  fading = setTimeout(() => rail.classList.remove("moving"), 1600);
};
const aim = (group, row, hint) => {
  if (aimed?.group !== group) aimed?.group.link.classList.remove("aimed");
  if (aimed) aimed.group.hint.textContent = "";
  aimed = group && { group, row };
  group?.link.classList.add("aimed");
  if (hint) group.hint.textContent = hint;
};
const fits = () => groups.length * PITCH <= height;
const slide = (value) => {
  offset = value;
  inner.style.translate = `0 ${offset}px`;
};

// The gesture. At the edge the names run along; left of it they stand still; beyond the panel it is called off.
let start = null;
const drag = (event) => {
  const area = strip.getBoundingClientRect();
  const y = Math.max(0, Math.min(height - .1, event.clientY - area.top));
  grip.style.translate = `0 ${area.top + y - 28}px`;
  line.style.top = `${y}px`;
  const names_ = names.getBoundingClientRect();
  const sideways = start.last - event.clientX > Math.abs(event.clientY - start.lastY);
  start.last = event.clientX;
  start.lastY = event.clientY;
  if (event.clientX < names_.left) {
    rail.classList.add("still");
    aim(null);
  } else if (event.clientX < area.left) {
    rail.classList.add("still");
    const at = Math.floor((event.clientY - area.top - offset) / PITCH);
    aim(groups[at] ?? null, null);
  } else {
    if (sideways && aimed) return; // on the way over
    rail.classList.remove("still");
    const row = last(rows, (each) => each.top <= y);
    const { group } = row;
    if (!fits()) slide(y - (group.index + Math.min(.999, (y - group.top) / group.height)) * PITCH);
    aim(group, row, row.card.querySelector("strong").textContent);
  }
};
const jump = ({ group, row }) => {
  history.pushState(null, "", `#${group.head.id}`);
  scrollTo(0, row && row.nth ? row.page - 60 : group.page - 8);
};
const press = (event) => {
  start = { x: event.clientX, y: event.clientY, last: event.clientX, lastY: event.clientY, moved: false };
  event.currentTarget.setPointerCapture(event.pointerId);
};
const move = (event) => {
  if (!start) return;
  if (!start.moved && Math.hypot(event.clientX - start.x, event.clientY - start.y) < 6) return;
  if (!start.moved) {
    start.moved = true;
    names.scrollTop = 0;
    show(true);
    rail.classList.add("dragging");
    slide(0);
  }
  drag(event);
};
const release = (event) => {
  if (!start) return;
  const { moved } = start;
  start = null;
  if (moved) {
    const goal = event.type === "pointerup" && aimed;
    aim(null);
    show(false);
    if (goal) jump(goal);
    update();
  } else if (event.currentTarget === grip && event.type === "pointerup") {
    if (rail.classList.contains("open")) return show(false);
    slide(0);
    show(true);
    const now = inner.querySelector("[aria-current]");
    names.scrollTop = now.offsetTop - names.offsetTop - height / 2;
  }
};
for (const area of [grip, strip]) {
  area.addEventListener("pointerdown", press);
  area.addEventListener("pointermove", move);
  area.addEventListener("pointerup", release);
  area.addEventListener("pointercancel", release);
}
inner.addEventListener("click", (event) => {
  const link = event.target.closest("a");
  if (!link) return;
  event.preventDefault();
  show(false);
  jump({ group: groups.find((group) => group.link === link) });
});
document.querySelector(".touch-top").addEventListener("click", () => show(false));
document.addEventListener("pointerdown", (event) => { if (!rail.contains(event.target)) show(false); });
addEventListener("scroll", () => { update(); moving(); }, { passive: true });
addEventListener("resize", layout);
document.fonts.ready.then(layout);

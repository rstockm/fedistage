"use strict";

// Date pickers for every date field, event combobox and tag chips for the talk details.
// Progressive enhancement: the plain fields stay the values that are posted.
(() => {
  const sources = document.querySelectorAll("[data-picker-texts]");
  if (!sources.length) return;
  const text = Object.assign({}, ...[...sources].map((source) => ({ ...source.dataset })));
  const lang = document.documentElement.lang || "de";

  const make = (tag, attributes = {}, ...children) => {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) {
      if (value !== null && value !== undefined && value !== false) node.setAttribute(name, value);
    }
    node.append(...children);
    return node;
  };
  const icon = (path) => {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const attributes = { viewBox: "0 0 24 24", width: 18, height: 18, fill: "none", stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true" };
    for (const [name, value] of Object.entries(attributes)) svg.setAttribute(name, value);
    const shape = document.createElementNS(svg.namespaceURI, "path");
    shape.setAttribute("d", path);
    svg.append(shape);
    return svg;
  };
  const CROSS = "M6 6l12 12M18 6L6 18";

  // Ignores case and diacritics.
  const fold = (value) => value.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLocaleLowerCase(lang).trim();
  const options = (id) => {
    try {
      const list = JSON.parse(document.getElementById(id).textContent);
      return Array.isArray(list) ? list.map(([name, count]) => ({ name, count, key: fold(name) })) : [];
    } catch {
      return [];
    }
  };

  // ---------------------------------------------------------------- Date

  const FIRST_YEAR = 1900;
  const now = new Date();
  const limit = new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate() + 365));
  const latest = { y: limit.getUTCFullYear(), m: limit.getUTCMonth() + 1, d: limit.getUTCDate() };
  const today = { y: now.getFullYear(), m: now.getMonth() + 1, d: now.getDate() };

  const utc = (y, m = 1, d = 1) => new Date(Date.UTC(y, m - 1, d));
  const format = (options) => {
    const formatter = new Intl.DateTimeFormat(lang, { ...options, timeZone: "UTC" });
    return (y, m, d) => formatter.format(utc(y, m, d));
  };
  const longDay = format({ day: "numeric", month: "long", year: "numeric" });
  const longMonth = format({ month: "long", year: "numeric" });
  const monthName = format({ month: "long" });
  const monthShort = format({ month: "short" });
  const weekdayShort = format({ weekday: "short" });
  const weekdayLong = format({ weekday: "long" });
  const write = ({ y, m, d }) => (d ? longDay(y, m, d) : m ? longMonth(y, m) : String(y));
  const days = (y, m) => utc(y, m + 1, 0).getUTCDate();

  // Same rules as apps/talks/dates.py.
  const valid = ({ y, m, d }) => {
    if (!y || y < FIRST_YEAR || y > latest.y) return false;
    if (m === 0 || d === 0) return false;
    if (m === undefined) return d === undefined;
    if (m < 1 || m > 12 || (y === latest.y && m > latest.m)) return false;
    if (d === undefined) return true;
    return d >= 1 && d <= days(y, m) && !(y === latest.y && m === latest.m && d > latest.d);
  };

  const MONTHS = [
    ["januar", "january", "janner"], ["februar", "february", "feber"], ["marz", "march", "maerz", "mrz"], ["april"],
    ["mai", "may"], ["juni", "june"], ["juli", "july"], ["august"], ["september"], ["oktober", "october"],
    ["november"], ["dezember", "december"],
  ];
  const monthNumber = (word) => {
    const found = MONTHS.findIndex((names) => names.some((name) => name === word || (word.length >= 3 && name.startsWith(word))));
    return found < 0 ? 0 : found + 1;
  };

  // Accepts 2025, 3.2025, März 2025, 25.3.2025, 25. März 2025, March 25, 2025 and 2025-03-25.
  const read = (input) => {
    const value = fold(input).replace(/\s+/g, " ").replace(/\.$/, "");
    const number = (part) => (part === undefined ? undefined : Number(part));
    let match;
    let parts = null;
    if ((match = value.match(/^(\d{4})(?:-(\d{1,2})(?:-(\d{1,2}))?)?$/))) {
      parts = { y: number(match[1]), m: number(match[2]), d: number(match[3]) };
    } else if ((match = value.match(/^(?:(\d{1,2})\. ?)?(\d{1,2}) ?[./] ?(\d{4})$/))) {
      parts = { y: number(match[3]), m: number(match[2]), d: number(match[1]) };
    } else if ((match = value.match(/^(?:(\d{1,2})(?:\.|st|nd|rd|th)? ?)?([a-z]+)\.? ?(\d{4})$/))) {
      parts = { y: number(match[3]), m: monthNumber(match[2]), d: number(match[1]) };
    } else if ((match = value.match(/^([a-z]+)\.? ?(\d{1,2})(?:st|nd|rd|th)?,? ?(\d{4})$/))) {
      parts = { y: number(match[3]), m: monthNumber(match[1]), d: number(match[2]) };
    }
    return parts && valid(parts) ? parts : null;
  };

  // Puts a picker before `anchor`. `store` writes the chosen date into the plain fields,
  // `opening` is called before the user starts to change it.
  const datePicker = ({ anchor, id, label, initial, refused: unread, describedBy, store, opening = () => {} }) => {
    let value = initial;
    // Something the server refused stays visible until another date is chosen.
    let refused = value ? "" : unread;

    let view = "years";
    let cursor = { ...today };

    const shown = make("span", { class: "pk-value" });
    const trigger = make("button", {
      type: "button", id: `${id}-trigger`, class: "pk-trigger", "aria-haspopup": "dialog", "aria-expanded": "false",
      "aria-controls": `${id}-dialog`, "aria-labelledby": `${id}-label ${id}-trigger`,
      "aria-describedby": describedBy,
    }, icon("M4 6h16v14H4zM4 10h16M8 3v4M16 3v4"), shown);
    const clear = make("button", { type: "button", class: "pk-icon pk-clear", "aria-label": text.dateClear, title: text.dateClear }, icon(CROSS));

    const typed = make("input", { type: "text", class: "pk-typed", "aria-label": text.dateType, placeholder: text.dateExample, autocomplete: "off", "aria-describedby": `${id}-feedback`, enterkeyhint: "done" });
    const feedback = make("p", { class: "pk-feedback", id: `${id}-feedback`, "aria-live": "polite" });
    const previous = make("button", { type: "button", class: "pk-icon", "aria-label": text.previous }, icon("M15 5l-7 7 7 7"));
    const next = make("button", { type: "button", class: "pk-icon", "aria-label": text.next }, icon("M9 5l7 7-7 7"));
    const title = make("button", { type: "button", class: "pk-title" });
    const heading = make("p", { class: "sr", "aria-live": "polite" });
    const table = make("table", { class: "pk-grid", role: "grid" });
    const chosen = make("p", { class: "pk-chosen", role: "status" });
    const reset = make("button", { type: "button", class: "pk-text" }, text.dateClear);
    const done = make("button", { type: "button", class: "btn pk-done" }, text.done);
    const dialog = make("div", { class: "pk-pop pk-calendar", id: `${id}-dialog`, role: "dialog", "aria-labelledby": `${id}-label` },
      typed, feedback,
      make("div", { class: "pk-nav" }, previous, title, next), heading,
      table, chosen,
      make("div", { class: "pk-foot" }, reset, done));
    dialog.hidden = true;

    const root = make("div", { class: "pk pk-date" },
      make("label", { id: `${id}-label`, for: `${id}-trigger` }, label),
      make("div", { class: "pk-field" }, trigger, clear),
      dialog);
    anchor.before(root);

    const paint = () => {
      const written = value ? write(value) : refused;
      shown.textContent = written || text.dateEmpty;
      shown.classList.toggle("pk-empty", !written);
      clear.hidden = !written;
      chosen.textContent = value ? write(value) : "";
      reset.disabled = !written;
    };

    // Takes a date over without telling anyone.
    const show = (parts) => {
      value = parts;
      refused = "";
      paint();
    };
    const set = (parts) => {
      show(parts);
      store(parts);
    };

    // The first of the twelve years on the page that holds `year`; pages end with the latest year.
    const firstOnPage = (year) => latest.y - 11 - Math.floor((latest.y - year) / 12) * 12;

    const cell = (parts, label, name, selected, current) => {
      const active = view === "years" ? parts.y === cursor.y : view === "months" ? parts.m === cursor.m : parts.d === cursor.d;
      const button = make("button", {
        type: "button", class: "pk-cell", tabindex: active ? 0 : -1, "aria-label": name,
        "aria-current": current ? "date" : null,
      }, label);
      button.disabled = !valid(parts);
      button.parts = parts;
      return make("td", { role: "gridcell", "aria-selected": selected ? "true" : "false" }, button);
    };

    const render = () => {
      table.textContent = "";
      table.dataset.view = view;
      const body = make("tbody");
      const rows = (cells, size) => {
        for (let start = 0; start < cells.length; start += size) body.append(make("tr", {}, ...cells.slice(start, start + size)));
      };
      let label;
      if (view === "years") {
        const first = firstOnPage(cursor.y);
        label = `${Math.max(first, FIRST_YEAR)} – ${first + 11}`;
        rows(Array.from({ length: 12 }, (_, index) => {
          const y = first + index;
          return y < FIRST_YEAR ? make("td") : cell({ y }, String(y), String(y), value?.y === y, today.y === y);
        }), 4);
        previous.disabled = first <= FIRST_YEAR;
        next.disabled = first + 12 > latest.y;
        table.setAttribute("aria-label", text.pickYear);
        title.removeAttribute("aria-label");
      } else if (view === "months") {
        const { y } = cursor;
        label = String(y);
        rows(Array.from({ length: 12 }, (_, index) => {
          const m = index + 1;
          return cell({ y, m }, monthShort(y, m), monthName(y, m), value?.y === y && value.m === m, today.y === y && today.m === m);
        }), 3);
        previous.disabled = y <= FIRST_YEAR;
        next.disabled = y >= latest.y;
        table.setAttribute("aria-label", text.pickMonth);
        title.setAttribute("aria-label", `${label}, ${text.toYears}`);
      } else {
        const { y, m } = cursor;
        label = longMonth(y, m);
        // 1 January 2024 was a Monday; weeks start on Monday (ISO).
        const week = Array.from({ length: 7 }, (_, index) => make("th", { scope: "col", abbr: weekdayLong(2024, 1, index + 1) }, weekdayShort(2024, 1, index + 1).replace(".", "")));
        table.append(make("thead", {}, make("tr", {}, ...week)));
        const blank = (utc(y, m, 1).getUTCDay() + 6) % 7;
        const cells = Array.from({ length: blank }, () => make("td"));
        for (let d = 1; d <= days(y, m); d += 1) {
          cells.push(cell({ y, m, d }, String(d), longDay(y, m, d), value?.y === y && value.m === m && value.d === d, today.y === y && today.m === m && today.d === d));
        }
        while (cells.length < 42) cells.push(make("td")); // the height stays the same from month to month
        rows(cells, 7);
        previous.disabled = y === FIRST_YEAR && m === 1;
        next.disabled = y === latest.y && m >= latest.m;
        table.setAttribute("aria-label", text.pickDay);
        title.setAttribute("aria-label", `${label}, ${text.toMonths}`);
      }
      table.append(body);
      title.textContent = label;
      title.disabled = view === "years";
      heading.textContent = label;
      paint();
    };

    const focusCell = () => (table.querySelector(".pk-cell[tabindex='0']:not(:disabled)") || table.querySelector(".pk-cell:not(:disabled)"))?.focus();

    // Keep the cursor inside the range.
    const clamp = () => {
      if (cursor.y < FIRST_YEAR) cursor = { y: FIRST_YEAR, m: 1, d: 1 };
      if (cursor.y > latest.y) cursor = { ...latest };
      if (cursor.y === latest.y && cursor.m > latest.m) cursor = { ...latest };
      cursor.d = Math.min(cursor.d, days(cursor.y, cursor.m));
      if (cursor.y === latest.y && cursor.m === latest.m) cursor.d = Math.min(cursor.d, latest.d);
    };

    // Move by days, months or years, whatever the grid shows.
    const move = (step) => {
      if (view === "years") cursor.y += step;
      else {
        const date = view === "months" ? utc(cursor.y, cursor.m + step) : utc(cursor.y, cursor.m, cursor.d + step);
        cursor = { y: date.getUTCFullYear(), m: date.getUTCMonth() + 1, d: view === "months" ? cursor.d : date.getUTCDate() };
      }
      clamp();
    };

    const page = (direction) => {
      if (view === "years") cursor.y += 12 * direction;
      else if (view === "months") cursor.y += direction;
      else {
        const date = utc(cursor.y, cursor.m + direction);
        cursor = { y: date.getUTCFullYear(), m: date.getUTCMonth() + 1, d: cursor.d };
      }
      clamp();
      render();
    };

    const follow = (parts) => {
      view = !parts ? "years" : parts.m ? "days" : "months";
      cursor = parts ? { y: parts.y, m: parts.m ?? (parts.y === today.y ? today.m : 1), d: parts.d ?? 1 } : { ...today };
      clamp();
      render();
    };

    let before = null; // the date as it was, while another one is being typed
    const open = () => {
      opening();
      before = value;
      typed.value = "";
      typed.removeAttribute("aria-invalid");
      feedback.textContent = "";
      follow(value);
      dialog.hidden = false;
      trigger.setAttribute("aria-expanded", "true");
      // No on-screen keyboard over the calendar on touch devices.
      if (window.matchMedia("(pointer: fine)").matches) typed.focus({ preventScroll: true });
      else focusCell();
      dialog.scrollIntoView({ block: "nearest" });
    };

    const close = (back = true) => {
      if (dialog.hidden) return;
      dialog.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
      if (back) trigger.focus();
    };

    trigger.addEventListener("click", () => (dialog.hidden ? open() : close()));
    clear.addEventListener("click", () => {
      opening();
      set(null);
      close(false);
      trigger.focus();
    });
    reset.addEventListener("click", () => {
      set(null);
      typed.value = "";
      feedback.textContent = "";
      follow(null);
      focusCell();
    });
    done.addEventListener("click", () => close());
    previous.addEventListener("click", () => {
      page(-1);
      if (previous.disabled) focusCell();
    });
    next.addEventListener("click", () => {
      page(1);
      if (next.disabled) focusCell();
    });
    title.addEventListener("click", () => {
      view = view === "days" ? "months" : "years";
      render();
      focusCell();
    });

    // Each step sets its precision; the user can stop at any of them.
    table.addEventListener("click", (event) => {
      const parts = event.target.closest(".pk-cell")?.parts;
      if (!parts) return;
      set({ ...parts });
      typed.value = "";
      feedback.textContent = "";
      typed.removeAttribute("aria-invalid");
      if (parts.d) {
        close();
        return;
      }
      view = parts.m ? "days" : "months";
      cursor = { ...cursor, ...parts };
      if (parts.m) cursor.d = 1;
      else cursor.m = parts.y === today.y ? today.m : 1;
      clamp();
      render();
      focusCell();
    });

    table.addEventListener("keydown", (event) => {
      if (!event.target.closest(".pk-cell")) return;
      const width = view === "years" ? 4 : view === "months" ? 3 : 7;
      const column = event.target.closest("td").cellIndex;
      const steps = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -width, ArrowDown: width };
      if (event.key in steps) move(steps[event.key]);
      else if (event.key === "Home") move(-column);
      else if (event.key === "End") move(width - 1 - column);
      else if (event.key === "PageUp" || event.key === "PageDown") {
        event.preventDefault();
        page(event.key === "PageUp" ? -1 : 1);
        focusCell();
        return;
      } else return;
      event.preventDefault();
      render();
      focusCell();
    });

    typed.addEventListener("input", () => {
      const parts = read(typed.value);
      typed.removeAttribute("aria-invalid");
      feedback.textContent = parts ? `→ ${write(parts)}` : "";
      // A half typed or impossible date must not stay behind.
      set(parts ?? before);
      if (parts) follow(parts);
    });
    typed.addEventListener("keydown", (event) => {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        focusCell();
      }
      if (event.key !== "Enter") return;
      event.preventDefault(); // never submits the form
      if (!typed.value.trim() || read(typed.value)) close();
      else {
        typed.setAttribute("aria-invalid", "true");
        feedback.textContent = text.dateUnknown;
      }
    });

    // On the document: a click on an empty spot of the calendar leaves the focus on the body.
    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || dialog.hidden) return;
      event.preventDefault();
      event.stopPropagation();
      close();
    });
    const outside = (event) => {
      if (!root.contains(event.target)) close(false);
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);

    paint();
    return { show, get value() { return value; } };
  };

  const changed = (...fields) => {
    for (const field of fields) field.dispatchEvent(new Event("change", { bubbles: true }));
  };

  // The day, month and year fields of a talk share one picker.
  const talkDate = () => {
    const fieldset = document.querySelector("fieldset.dates");
    if (!fieldset) return;
    const fields = { d: fieldset.querySelector("[name=day]"), m: fieldset.querySelector("[name=month]"), y: fieldset.querySelector("[name=year]") };
    const raw = [fields.d.value, fields.m.value, fields.y.value].map((part) => part.trim());
    const optional = (part) => (part === "" ? undefined : Number(part));
    const stored = { d: optional(raw[0]), m: optional(raw[1]), y: optional(raw[2]) };
    datePicker({
      anchor: fieldset,
      id: "date",
      label: fieldset.dataset.label,
      initial: valid(stored) ? stored : null,
      refused: raw.filter(Boolean).join("."),
      describedBy: document.getElementById("date-error") ? "date-hint date-error" : "date-hint",
      store: (parts) => {
        fields.d.value = parts?.d ?? "";
        fields.m.value = parts?.m ?? "";
        fields.y.value = parts?.y ?? "";
        changed(...Object.values(fields));
      },
    });
    fieldset.hidden = true;
  };

  // `2025`, `2025-03` or `2025-03-25`, as stored: the length is the precision.
  const iso = (parts) => (parts ? [parts.y, parts.m, parts.d].filter(Boolean).map((part) => String(part).padStart(2, "0")).join("-") : "");
  const earlier = (one, other) => {
    const length = Math.min(one.length, other.length);
    return one.slice(0, length) < other.slice(0, length);
  };

  // Every `input[data-date]` gets a picker. `data-date-until` names the field with the end of the
  // range: it takes the date of the start, unless a later end of its own was set.
  const dateFields = () => {
    const pickers = new Map();
    for (const input of document.querySelectorAll("input[data-date]")) {
      const label = document.querySelector(`label[for="${input.id}"]`);
      let was = null; // start and end before the start was changed
      const picker = datePicker({
        anchor: input,
        id: input.id,
        label: label.textContent,
        initial: read(input.value),
        refused: input.value.trim(),
        describedBy: input.getAttribute("aria-describedby"),
        opening: () => {
          const end = pickers.get(input.dataset.dateUntil);
          if (end) was = { start: iso(picker.value), end: iso(end.picker.value), text: end.input.value };
        },
        store: (parts) => {
          input.value = iso(parts);
          changed(input);
          const end = pickers.get(input.dataset.dateUntil);
          if (!end || !was) return;
          const start = iso(parts);
          // An end that cannot be read stays as it is.
          const follows = start && start !== was.start && (!was.text.trim() || Boolean(was.end && (was.end === was.start || earlier(was.end, start))));
          end.input.value = follows ? start : was.text;
          end.picker.show(read(end.input.value));
          changed(end.input);
        },
      });
      pickers.set(input.id, { input, picker });
      label.remove();
      input.type = "hidden";
    }
  };

  // ---------------------------------------------------------------- Suggestions

  // The listbox of a combobox: `matches` names what to offer, `choose` takes one.
  const suggestions = (input, { id, label, matches, choose, selected }) => {
    const list = make("ul", { class: "pk-pop pk-list", id, role: "listbox", "aria-label": label });
    list.hidden = true;
    for (const [name, value] of Object.entries({ role: "combobox", "aria-expanded": "false", "aria-controls": id, "aria-autocomplete": "list", autocomplete: "off", spellcheck: "false" })) {
      input.setAttribute(name, value);
    }
    let items = [];
    let active = -1;
    let filter = "";

    const highlight = (index) => {
      active = index;
      [...list.children].forEach((node, position) => node.classList.toggle("pk-active", position === index));
      if (index < 0) input.removeAttribute("aria-activedescendant");
      else {
        input.setAttribute("aria-activedescendant", list.children[index].id);
        list.children[index].scrollIntoView({ block: "nearest" });
      }
    };
    const close = () => {
      list.hidden = true;
      input.setAttribute("aria-expanded", "false");
      highlight(-1);
    };
    const open = (query = "") => {
      filter = query;
      const key = fold(query);
      items = matches().filter((item) => item.key.includes(key));
      list.textContent = "";
      items.forEach((item, index) => {
        list.append(make("li", { class: "pk-option", id: `${id}-${index}`, role: "option", "aria-selected": selected(item) ? "true" : "false" },
          make("span", { class: "pk-name" }, item.name),
          make("span", { class: "pk-count", "aria-hidden": "true" }, String(item.count))));
      });
      highlight(-1);
      list.hidden = !items.length;
      input.setAttribute("aria-expanded", String(items.length > 0));
    };

    const pick = (index) => {
      const item = items[index];
      if (item) choose(item);
    };
    // The field keeps the focus while the list is clicked or scrolled.
    list.addEventListener("mousedown", (event) => event.preventDefault());
    list.addEventListener("click", (event) => {
      const node = event.target.closest("[role=option]");
      if (node) pick([...list.children].indexOf(node));
    });
    input.addEventListener("focus", () => open());
    input.addEventListener("click", () => {
      if (list.hidden) open();
    });
    input.addEventListener("blur", close);
    input.addEventListener("keydown", (event) => {
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        if (list.hidden) open(event.altKey ? "" : filter);
        if (list.hidden) return;
        const step = event.key === "ArrowDown" ? 1 : -1;
        highlight(active < 0 ? (step > 0 ? 0 : items.length - 1) : (active + step + items.length) % items.length);
      } else if (event.key === "Escape" && !list.hidden) {
        event.preventDefault();
        event.stopPropagation();
        close();
      } else if (event.key === "Enter") {
        event.preventDefault(); // never submits the form
      }
    });
    return { list, open, close, pick, get active() { return active; } };
  };

  const eventBox = () => {
    const input = document.getElementById("event");
    if (!input) return;
    const known = options("event-options");
    const hint = make("p", { class: "hint pk-new", id: "event-new", "aria-live": "polite" });
    const same = (name) => name.toLocaleLowerCase(lang) === input.value.trim().toLocaleLowerCase(lang);
    const tell = () => {
      const fresh = input.value.trim() && !known.some((item) => same(item.name));
      hint.textContent = fresh && known.length ? text.eventNew : "";
    };
    const box = suggestions(input, {
      id: "event-list",
      label: text.eventList,
      matches: () => known,
      selected: (item) => same(item.name),
      choose: (item) => {
        input.value = item.name;
        box.close();
        tell();
      },
    });
    const root = make("div", { class: "pk pk-combo" });
    input.before(root);
    root.append(input, box.list);
    root.after(hint);
    input.setAttribute("aria-describedby", hint.id);
    input.addEventListener("input", () => {
      box.open(input.value);
      tell();
    });
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.isComposing) {
        if (box.active >= 0) box.pick(box.active);
        else box.close();
      }
      if (event.key === "Tab") box.close();
    });
    tell();
  };

  const tagBox = () => {
    const holder = document.getElementById("tags");
    const label = document.querySelector("label[for=tags]");
    if (!holder || !label) return;
    const known = options("tag-options");
    const limit = holder.maxLength > 0 ? holder.maxLength : 500;
    const lower = (name) => name.toLocaleLowerCase(lang);
    const chosen = [];

    const input = make("input", { type: "text", id: "tags-search", class: "pk-search", enterkeyhint: "enter", "aria-describedby": "tags-new" });
    const chips = make("ul", { class: "pk-chips", "aria-label": text.tagsChosen });
    const hint = make("p", { class: "hint pk-new", id: "tags-new", "aria-live": "polite" });
    let box;

    // Text that is typed but not yet confirmed is submitted too.
    const store = () => {
      const pending = input.value.trim();
      holder.value = [...chosen, ...(pending ? [pending] : [])].join(", ").slice(0, limit);
    };
    const tell = () => {
      const pending = input.value.trim();
      const fresh = pending && !known.some((item) => lower(item.name) === lower(pending)) && !chosen.some((name) => lower(name) === lower(pending));
      hint.textContent = fresh ? text.tagsNew.replace("{name}", () => pending) : "";
    };
    const paint = () => {
      chips.textContent = "";
      chosen.forEach((name, index) => {
        const remove = make("button", { type: "button", class: "pk-icon", "aria-label": text.tagsRemove.replace("{name}", () => name) }, icon(CROSS));
        remove.addEventListener("click", () => {
          chosen.splice(index, 1);
          paint();
          store();
          input.focus();
        });
        chips.append(make("li", { class: "pk-chip" }, make("span", {}, name), remove));
      });
      input.placeholder = chosen.length ? "" : text.tagsSearch;
    };
    // False if the field is full.
    const add = (value, respell = true) => {
      const name = value.trim().replace(/\s+/g, " ");
      if (!name || chosen.some((other) => lower(other) === lower(name))) return true;
      const spelled = (respell && known.find((item) => lower(item.name) === lower(name))?.name) || name;
      if ([...chosen, spelled].join(", ").length > limit) return false;
      chosen.push(spelled);
      paint();
      return true;
    };
    const settle = (rest, full) => {
      input.value = rest;
      store();
      tell();
      if (full) hint.textContent = text.tagsFull;
    };

    box = suggestions(input, {
      id: "tags-list",
      label: text.tagsList,
      matches: () => known.filter((item) => !chosen.some((name) => lower(name) === lower(item.name))),
      selected: () => false,
      choose: (item) => {
        const fits = add(item.name);
        settle("", !fits);
        box.open();
      },
    });

    for (const name of holder.value.split(",")) add(name, false); // stored tags keep their spelling
    holder.type = "hidden";
    label.htmlFor = input.id;
    label.textContent = text.tags;
    const field = make("div", { class: "pk-tags" }, chips, input);
    const root = make("div", { class: "pk pk-combo" }, field, box.list);
    holder.before(root);
    root.after(hint);
    paint();

    field.addEventListener("click", (event) => {
      if (event.target === field || event.target === chips) input.focus();
    });
    input.addEventListener("input", (event) => {
      if (input.value.includes(",") && !event.isComposing) {
        const parts = input.value.split(",");
        const rest = parts.pop().trimStart();
        const full = parts.filter((part) => !add(part)).length > 0;
        settle(rest, full);
      } else {
        store();
        tell();
      }
      box.open(input.value);
    });
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.isComposing) {
        const item = box.active >= 0;
        if (item) box.pick(box.active);
        else if (input.value.trim()) {
          const fits = add(input.value);
          settle(fits ? "" : input.value, !fits);
          box.open();
        }
      } else if (event.key === "Backspace" && !input.value && chosen.length) {
        event.preventDefault();
        chosen.pop();
        paint();
        store();
        box.open();
      } else if (event.key === "Tab") box.close();
    });
  };

  talkDate();
  dateFields();
  eventBox();
  tagBox();
})();

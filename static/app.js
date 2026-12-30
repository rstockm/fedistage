"use strict";

// Suggestions, e.g. for the hashtag: a click puts the value into the field.
for (const button of document.querySelectorAll("[data-fill]")) {
  const field = document.getElementById(button.dataset.fill);
  button.hidden = false;
  button.addEventListener("click", () => {
    field.value = button.value;
    field.focus();
  });
}

// The narrow search field has no room for the full placeholder.
const search = document.querySelector("input[data-narrow]");
if (search) {
  const narrow = window.matchMedia("(max-width: 640px)");
  const wide = search.placeholder;
  const fit = () => (search.placeholder = narrow.matches ? search.dataset.narrow : wide);
  narrow.addEventListener("change", fit);
  fit();
}

// One idempotency key per rendered form, so a double submit posts once.
const setKeys = (root) => {
  for (const input of root.querySelectorAll('input[name="key"]')) {
    input.value = window.crypto.randomUUID
      ? window.crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
  }
};
setKeys(document);

// Player: all slides lie side by side in one scrolling strip, so paging never reloads the page
// and swiping is the browser's own. Without script the arrows are ordinary links.
const player = document.querySelector("[data-player]");
if (player) {
  const stage = player.querySelector("[data-stage]");
  const slides = JSON.parse(document.getElementById("reel").textContent);
  const first = stage.querySelector("img");
  const folio = player.querySelector("[data-folio]");
  const spoken = player.querySelector(".folio .sr");
  const scrub = player.querySelector("[data-scrub]");
  const full = player.querySelector("[data-full]");
  const steps = [player.querySelector("[data-prev]"), player.querySelector("[data-next]")];
  const total = slides.length;
  const address = (url, n) => url.replace(/\/s\/\d+\//, `/s/${n}/`);
  const here = window.location.pathname.includes("/s/")
    ? window.location.pathname
    : new URL(document.querySelector("link[rel=canonical]").href).pathname;
  let current = Number(player.dataset.position);
  let width = 0;
  let timer = 0;
  let request = new AbortController();

  player.closest(".viewer").style.setProperty("--ratio", first.width && first.height ? first.getAttribute("width") / first.getAttribute("height") : 16 / 9);
  const pictures = slides.map((slide, index) => {
    if (index === current - 1) return first;
    const img = new Image();
    img.alt = slide.alt;
    img.decoding = "async";
    return img;
  });
  stage.replaceChildren(...pictures.map((img) => {
    const frame = document.createElement("div");
    frame.append(img);
    return frame;
  }));
  stage.classList.add("reel");

  // The neighbours are fetched ahead, so the next slide is there when it is asked for.
  const load = (n) => {
    for (let i = Math.max(0, n - 3); i < Math.min(total, n + 3); i += 1) {
      if (!pictures[i].getAttribute("src")) pictures[i].src = slides[i].src;
    }
  };

  // Buttons of the conversation and the reactions have to lead back to the slide on show.
  // The side column is left alone: it comes fresh from its slide's page.
  const outside = (selector) => [...document.querySelectorAll(selector)].filter((el) => !el.closest(".side"));
  const retarget = () => {
    for (const form of outside('.viewer form[action*="/s/"]')) form.action = address(form.getAttribute("action"), current);
    for (const input of outside('.viewer input[name="next"], .language input[name="next"]')) input.value = address(here, current) + (input.value.match(/#.*/)?.[0] ?? "");
    for (const link of outside(".viewer a.answer, .viewer .replyform .hint a")) link.href = address(link.getAttribute("href"), current);
  };
  player.retarget = retarget;

  // Text, share link and material belong to one slide: taken from that slide's own page.
  const details = async () => {
    request.abort();
    request = new AbortController();
    const { signal } = request;
    const side = document.querySelector(".viewer .side");
    try {
      const response = await fetch(address(here, current), { signal });
      if (!response.ok) throw new Error(response.status);
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      if (signal.aborted) return;
      const next = page.querySelector(".viewer .side");
      // A link that was typed but not sent goes along.
      const typed = side.querySelector("#link")?.value;
      if (typed) {
        next.querySelector("#link").value = typed;
        next.querySelector("#scope").value = side.querySelector("#scope").value;
        next.querySelector("details").open = true;
      }
      side.replaceWith(next);
      setKeys(next);
      setCopy(next);
      document.title = page.title;
      document.querySelector("link[rel=canonical]").href = page.querySelector("link[rel=canonical]").href;
      retarget();
    } catch {
      if (!signal.aborted) window.location.assign(address(here, current));
    }
  };

  const mark = () => {
    folio.textContent = current;
    scrub.value = current;
    pictures.forEach((img, index) => img.parentElement.setAttribute("aria-hidden", index !== current - 1));
    scrub.style.setProperty("--done", `${total > 1 ? ((current - 1) / (total - 1)) * 100 : 100}%`);
    steps.forEach((link, index) => {
      const n = current + (index ? 1 : -1);
      if (n < 1 || n > total) {
        link.removeAttribute("href"); // stays focusable, so the keyboard is not thrown out
        link.setAttribute("role", "link");
        link.setAttribute("tabindex", "0");
        link.setAttribute("aria-disabled", "true");
      } else {
        link.href = address(here, n);
        for (const name of ["role", "tabindex", "aria-disabled"]) link.removeAttribute(name);
      }
    });
  };
  const show = (n) => {
    if (n === current) return;
    current = n;
    load(n);
    mark();
    window.clearTimeout(timer);
    // What still shows the previous slide must not be used: "post as image" would post it.
    request.abort();
    document.querySelector(".viewer .side").inert = true;
    // Only once the paging has come to rest.
    timer = window.setTimeout(() => {
      window.history.replaceState(null, "", address(here, current));
      spoken.textContent = spoken.textContent.replace(/\d+/, current); // read out once, not while swiping
      retarget();
      details();
    }, 300);
  };
  const go = (n) => {
    const target = Math.min(total, Math.max(1, n));
    show(target);
    stage.scrollLeft = (target - 1) * stage.clientWidth; // a cut, like any slide show
  };

  stage.addEventListener("scroll", () => {
    if (stage.clientWidth !== width) return; // resizing, not paging
    const n = Math.round(stage.scrollLeft / width) + 1;
    if (n >= 1 && n <= total) show(n);
  }, { passive: true });
  // Rotating, resizing and full screen keep the slide.
  new ResizeObserver(() => {
    width = stage.clientWidth;
    stage.scrollLeft = (current - 1) * width;
  }).observe(stage);
  // A zoomed slide is panned, not paged.
  window.visualViewport?.addEventListener("resize", () => {
    stage.style.overflowX = window.visualViewport.scale > 1.01 ? "hidden" : "";
    stage.scrollLeft = (current - 1) * stage.clientWidth;
  });

  steps.forEach((link, index) => link.addEventListener("click", (event) => {
    if (event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    go(current + (index ? 1 : -1));
  }));
  scrub.hidden = false;
  scrub.addEventListener("input", () => go(Number(scrub.value)));
  load(current);
  mark();

  // Full screen; where the browser cannot (iPhone), the stage covers the window instead.
  // The controls stay out of the way: a mouse brings them up only near the bottom edge,
  // a finger by tapping the middle. Paging never shows them.
  const pager = player.querySelector(".pager");
  let fading = 0;
  let resting = 0;
  let pointer = "mouse";
  let last = "";
  const controls = (on) => {
    window.clearTimeout(fading);
    player.classList.toggle("idle", !on);
  };
  const peek = () => { // for fingers, which cannot hover
    controls(true);
    fading = window.setTimeout(() => controls(false), 2500);
  };
  const cursor = () => {
    player.classList.remove("still");
    window.clearTimeout(resting);
    resting = window.setTimeout(() => player.classList.add("still"), 2500);
  };
  const cover = (on) => {
    player.classList.toggle("full", on);
    document.body.classList.toggle("presenting", on);
    // The rest of the page is out of reach while the stage covers it.
    for (let el = player; el !== document.body; el = el.parentElement) {
      for (const other of el.parentElement.children) if (other !== el) other.inert = on;
    }
    if (on) {
      player.tabIndex = -1;
      player.focus({ preventScroll: true }); // so that space pages instead of pressing the button
    }
    window.clearTimeout(resting);
    player.classList.toggle("still", on);
    // Without a mouse the way out has to be shown once.
    if (on && window.matchMedia("(hover: none)").matches) peek();
    else controls(!on);
    const label = on ? full.dataset.leave : full.dataset.enter;
    full.title = label;
    full.setAttribute("aria-label", label);
  };
  const toggle = () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else if (player.classList.contains("full")) cover(false);
    else if (player.requestFullscreen) player.requestFullscreen().catch(() => cover(true));
    else cover(true);
  };
  document.addEventListener("fullscreenchange", () => cover(document.fullscreenElement === player));
  full.hidden = false;
  full.addEventListener("click", toggle);
  player.addEventListener("pointermove", (event) => {
    const at = `${event.clientX},${event.clientY}`;
    // Some browsers report a move when only the picture under a resting mouse changes.
    if (event.pointerType !== "mouse" || at === last || !player.classList.contains("full")) return;
    last = at;
    cursor();
    if (!event.buttons) controls(event.clientY > window.innerHeight - 120); // dragging the scrubber keeps them
  });
  player.addEventListener("pointerdown", (event) => { pointer = event.pointerType; });
  // A tap does not focus on iOS, so it has to be counted by itself.
  pager.addEventListener("pointerdown", (event) => { if (event.pointerType !== "mouse") peek(); });
  // In full screen: left third back, right third on, the middle shows or hides the controls.
  stage.addEventListener("click", (event) => {
    if (!player.classList.contains("full")) return;
    const at = event.clientX / window.innerWidth;
    if (at >= 1 / 3 && at <= 2 / 3) {
      if (pointer !== "mouse") player.classList.contains("idle") ? peek() : controls(false);
      return;
    }
    controls(false);
    go(current + (at < 1 / 3 ? -1 : 1));
  });

  document.addEventListener("keydown", (event) => {
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "Tab") { // brings the hidden controls within reach
      if (player.classList.contains("full")) controls(true);
      return;
    }
    if (event.target.closest("input:not([type=range]), textarea, select, [contenteditable]")) return;
    const covering = player.classList.contains("full");
    const pressable = event.target.closest("a, button, summary");
    let n = 0;
    if (event.key === "ArrowLeft") n = current - 1;
    else if (event.key === "ArrowRight") n = current + 1;
    // Presenter remotes and space only in full screen; on the page these keys scroll.
    else if (covering && (event.key === "PageDown" || (event.key === " " && !event.shiftKey && !pressable))) n = current + 1;
    else if (covering && (event.key === "PageUp" || (event.key === " " && event.shiftKey && !pressable))) n = current - 1;
    else if (covering && event.key === "Home") n = 1;
    else if (covering && event.key === "End") n = total;
    else if (event.key === "f" && !event.shiftKey) return toggle();
    else if (event.key === "Escape" && covering && !document.fullscreenElement) return cover(false);
    else return;
    event.preventDefault();
    if (covering) {
      controls(false);
      if (pager.contains(document.activeElement)) player.focus({ preventScroll: true }); // a focus ring would keep them
    }
    go(Math.min(total, Math.max(1, n)));
  });
}

function setCopy(root) {
  for (const button of root.querySelectorAll("[data-copy]")) {
    button.hidden = false;
    button.addEventListener("click", async () => {
      const field = document.getElementById(button.dataset.copy);
      const status = document.querySelector("[data-copy-status]");
      try {
        await navigator.clipboard.writeText(field.value);
        status.textContent = button.dataset.done;
      } catch {
        field.focus();
        field.select();
        status.textContent = button.dataset.manual;
      }
    });
  }
}
setCopy(document);

const conversation = document.querySelector("#gespraech[data-src]");
if (conversation) {
  fetch(conversation.dataset.src, { headers: { "X-Fragment": "1" } })
    .then((response) => {
      if (!response.ok) throw new Error(response.status);
      return response.text();
    })
    .then((html) => {
      conversation.innerHTML = html; // our own, server-escaped fragment
      setKeys(conversation);
      player?.retarget();
      if (window.location.hash === "#gespraech") {
        conversation.closest("section").scrollIntoView();
        if (new URLSearchParams(window.location.search).has("an")) {
          conversation.querySelector("textarea")?.focus({ preventScroll: false });
        }
      }
    })
    .catch(() => {
      const note = document.createElement("p");
      note.className = "notice";
      note.textContent = conversation.dataset.error;
      conversation.prepend(note);
    });
}

const percent = (done, total) =>
  (done / total).toLocaleString(document.documentElement.lang, { style: "percent" });

// Upload with progress; without JavaScript the form is submitted as usual.
for (const form of document.querySelectorAll("form[data-upload]")) {
  const box = form.querySelector("[data-upload-progress]");
  const bar = box.querySelector("progress");
  const text = box.querySelector("[data-upload-text]");
  const error = form.querySelector("[data-upload-error]");
  const button = form.querySelector("button[type=submit]");
  const drop = form.querySelector("[data-drop]");
  const input = drop.querySelector("input[type=file]");
  let busy = false;
  const refuse = (message) => {
    error.textContent = message;
    error.hidden = false;
  };
  const show = (active) => {
    busy = active;
    box.hidden = !active;
    button.disabled = active;
    bar.removeAttribute("value");
    text.textContent = "";
  };
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const request = new XMLHttpRequest();
    const fail = (message) => {
      show(false);
      input.value = ""; // so that choosing the same file again starts again
      refuse(message || error.dataset.uploadError);
    };
    request.upload.addEventListener("progress", ({ lengthComputable, loaded, total }) => {
      if (!lengthComputable) return;
      bar.value = loaded / total;
      text.textContent = percent(loaded, total);
    });
    request.upload.addEventListener("load", () => {
      bar.removeAttribute("value");
      text.textContent = text.dataset.saving;
    });
    request.addEventListener("load", () => {
      const answer = request.response; // null if it is not JSON, e.g. an error page
      if (answer?.next) window.location.assign(answer.next);
      else fail(answer?.error);
    });
    request.addEventListener("error", () => fail());
    request.open("POST", form.action);
    request.responseType = "json";
    request.setRequestHeader("X-Requested-With", "XMLHttpRequest");
    error.hidden = true;
    show(true);
    request.send(new FormData(form));
  });
  // Choosing or dropping a file is enough: the button is only needed without JavaScript.
  button.hidden = true;
  input.classList.add("sr"); // the whole area is the button now; the field keeps the keyboard
  const auto = form.querySelector("[data-upload-auto]");
  auto.hidden = false;
  input.setAttribute("aria-describedby", auto.id); // said only where it is true
  input.addEventListener("change", () => {
    if (input.files.length && !busy) form.requestSubmit();
  });
  drop.addEventListener("dragover", (event) => {
    event.preventDefault();
    drop.classList.add("over");
  });
  drop.addEventListener("dragleave", (event) => {
    if (!drop.contains(event.relatedTarget)) drop.classList.remove("over");
  });
  drop.addEventListener("drop", (event) => {
    event.preventDefault();
    drop.classList.remove("over");
    const { files } = event.dataTransfer;
    if (busy || !files.length) return;
    if (files.length > 1) return refuse(drop.dataset.one);
    // Dropping ignores `accept`, which matters where only a PDF is offered.
    const name = files[0].name.toLowerCase();
    if (!input.accept.split(",").some((suffix) => name.endsWith(suffix))) return refuse(drop.dataset.type);
    input.files = files;
    form.requestSubmit();
  });
  // Coming back with the browser's back button restores the page as it was left.
  window.addEventListener("pageshow", (event) => {
    if (!event.persisted) return;
    input.value = "";
    show(false);
  });
}

// A file dropped beside the area must not be opened by the browser instead of the page.
if (document.querySelector("[data-drop]")) {
  for (const type of ["dragover", "drop"]) {
    document.addEventListener(type, (event) => {
      if (event.dataTransfer?.types.includes("Files")) event.preventDefault();
    });
  }
}

const poll = document.querySelector("[data-poll]");
if (poll) {
  const bar = poll.querySelector("progress");
  const count = poll.querySelector("[data-count]");
  const total_ = count.querySelector("[data-total]");
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  let shown = 0;
  let loading = false;
  // The newest finished slide is laid on top of the pile; one picture is fetched at a time.
  const show = (position) => {
    if (loading || position <= shown) return;
    loading = true;
    const image = new Image();
    image.alt = "";
    image.addEventListener("load", () => {
      const pile = poll.querySelector(".pile-view");
      pile.append(image);
      image.animate(
        [{ opacity: 0, transform: "translate(-18px, 18px) scale(.97)" }, { opacity: 1, transform: "none" }],
        { duration: still.matches ? 0 : 420, easing: "cubic-bezier(.22, .8, .24, 1)" },
      ).finished.then(() => {
        for (const old of pile.querySelectorAll("img, [data-empty]")) if (old !== image) old.remove();
      });
      shown = position;
      loading = false;
    });
    image.addEventListener("error", () => { loading = false; });
    image.src = poll.dataset.image.replace(/0\.png$/, `${position}.png`);
  };
  const check = async () => {
    try {
      const response = await fetch(poll.dataset.poll);
      if (response.status === 404) {
        window.location.reload(); // cancelled in another tab
        return;
      }
      const { state, done, total } = await response.json();
      if (state !== "queued" && state !== "processing") {
        window.location.reload();
        return;
      }
      if (total) {
        bar.value = done / total;
        count.hidden = false;
        count.querySelector("[data-done]").textContent = done;
        total_.textContent = total_.dataset.of.replace("{total}", total);
        if (done) show(done);
      }
    } catch {
      // Try again.
    }
    window.setTimeout(check, 1000);
  };
  check();
}

// Account menu: close on Escape and on a click elsewhere.
const menu = document.querySelector("[data-menu]");
if (menu) {
  document.addEventListener("click", (event) => {
    if (!menu.contains(event.target)) menu.open = false;
  });
  menu.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !menu.open) return;
    menu.open = false;
    menu.querySelector("summary").focus();
  });
}

// Login: name the home server on the button.
const account = document.querySelector("[data-account]");
if (account) {
  const button = document.querySelector("[data-continue]");
  const fallback = button.textContent;
  const update = () => {
    const match = account.value.trim().match(/^(?:https?:\/\/([^/\s]+)\/\S+|@?[^@\s/]+@([^@\s/]+))$/);
    const host = match && (match[1] || match[2]);
    button.textContent = host ? button.dataset.continue.replace("%s", host) : fallback;
  };
  account.addEventListener("input", update);
  update();
}

// Comment pictures that fail to load make way for the initial underneath.
document.addEventListener("error", (event) => {
  if (event.target.matches?.(".avatar img")) event.target.remove();
}, true);
for (const img of document.querySelectorAll(".avatar img")) {
  if (img.complete && !img.naturalWidth) img.remove(); // failed before this script ran
}

// Overview: likes, boosts and comments are asked for once a card comes into view.
const numbers = new Map(); // address -> promise of the fragment
const lanes = [Promise.resolve(), Promise.resolve()]; // at most two requests at a time
let turn = 0;
const ask = (url, tries = 4) => fetch(url).then((response) => {
  if (response.status === 503 && tries > 1) { // the server is busy with others
    return new Promise((done) => window.setTimeout(done, 1000)).then(() => ask(url, tries - 1));
  }
  return response.ok ? response.text() : "";
}).catch(() => "");
const watcher = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target } of entries) {
    if (!isIntersecting) continue;
    watcher.unobserve(target);
    const url = target.dataset.stats;
    if (!numbers.has(url)) {
      turn = 1 - turn;
      lanes[turn] = lanes[turn].then(() => ask(url));
      numbers.set(url, lanes[turn]);
    }
    numbers.get(url).then((html) => {
      target.querySelector(".stats").innerHTML = html; // our own, server-escaped fragment
    });
  }
}, { rootMargin: "200px" });

// Overview: the pile below a card unrolls all slides of that talk under its row.
let leaveGrid = new AbortController();
const setupGrid = (grid) => {
  leaveGrid.abort(); // the filters may have replaced an earlier grid
  if (!grid) return;
  leaveGrid = new AbortController();
  for (const pile of grid.querySelectorAll("[data-stats]")) watcher.observe(pile);
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  const timing = (duration, extra) => ({ duration: still.matches ? 0 : duration, easing: "cubic-bezier(.22, .8, .24, 1)", ...extra });
  const fragments = new Map();
  let open = null; // { card, drawer }
  let wanted = null;

  // Put the drawer after the last card of the row and join its surface to the card's rim.
  const place = (card, drawer) => {
    const row = [...grid.querySelectorAll(":scope > .talk")].filter((item) => item.offsetTop === card.offsetTop);
    const last = row[row.length - 1];
    if (last.nextElementSibling !== drawer) last.after(drawer);
    const halo = parseFloat(getComputedStyle(grid).getPropertyValue("--halo"));
    const tray = drawer.getBoundingClientRect();
    const box = card.getBoundingClientRect();
    const left = Math.round(box.left - halo) - tray.left; // whole pixels keep the hairline joined
    const right = Math.round(box.right + halo) - tray.left;
    drawer.style.setProperty("--tab-left", `${left}px`);
    drawer.style.setProperty("--tab-right", `${right}px`);
    drawer.classList.toggle("flush-left", left < 1);
    drawer.classList.toggle("flush-right", right > tray.width - 1);
  };

  // The negative margin swallows the grid gap, so the rows below move without a jump.
  const frames = (drawer) => {
    const gap = getComputedStyle(grid).rowGap;
    return [
      { height: "0px", marginTop: `-${gap}`, opacity: 0 },
      { height: `${drawer.offsetHeight}px`, marginTop: "0px", opacity: 1 },
    ];
  };

  const mark = (card, expanded) => {
    card.classList.toggle("open", expanded);
    card.querySelector("[data-pile]").setAttribute("aria-expanded", expanded);
  };

  const close = () => {
    if (!open) return;
    const { card, drawer } = open;
    open = null;
    mark(card, false);
    drawer.inert = true;
    drawer.animate(frames(drawer).reverse(), timing(320, { fill: "forwards" })).finished.then(() => drawer.remove());
  };

  const show = async (card, link) => {
    wanted = card;
    let html = fragments.get(link.href);
    if (!html) {
      const response = await fetch(link.href, { headers: { "X-Fragment": "1" } });
      if (!response.ok) throw new Error(response.status);
      html = await response.text();
      fragments.set(link.href, html);
    }
    if (wanted !== card) return; // another pile was chosen meanwhile
    close();
    const drawer = document.createElement("li");
    drawer.className = "drawer";
    drawer.innerHTML = `<div><div class="tray">${html}</div></div>`; // our own, server-escaped fragment
    place(card, drawer);
    open = { card, drawer };
    mark(card, true);
    const grow = drawer.animate(frames(drawer), timing(460));
    drawer.querySelectorAll(".carpet > li").forEach((item, index) => {
      item.animate(
        [{ opacity: 0, transform: "translateY(-14px) scale(.94)" }, { opacity: 1, transform: "none" }],
        timing(380, { delay: still.matches ? 0 : 90 + Math.min(index * 26, 650), fill: "backwards" }),
      );
    });
    await grow.finished;
    if (open?.drawer === drawer && card.getBoundingClientRect().top > window.innerHeight * 0.4) {
      card.scrollIntoView({ behavior: still.matches ? "auto" : "smooth", block: "start" });
    }
  };

  for (const link of grid.querySelectorAll("[data-pile]")) {
    link.setAttribute("aria-expanded", "false");
    link.addEventListener("click", (event) => {
      if (event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      const card = link.closest(".talk");
      if (open?.card === card) {
        wanted = null;
        close();
        return;
      }
      show(card, link).catch(() => window.location.assign(link.href));
    });
  }

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !open || document.querySelector("[data-menu][open]")) return;
    if (event.target.closest("[data-facets], .heading.results, [data-rail]")) return; // closes that one instead
    const link = open.card.querySelector("[data-pile]");
    wanted = null;
    close();
    link.focus();
  }, { signal: leaveGrid.signal });

  new ResizeObserver(() => {
    if (open) place(open.card, open.drawer);
  }).observe(grid);
};
setupGrid(document.querySelector("[data-grid]"));

// Overview: the tab below the chosen grouping unrolls a window to jump to a group.
let facetsOpen = false;
let toggleFacets = null;
let leaveFacets = new AbortController();
const setupFacets = (root) => {
  leaveFacets.abort();
  toggleFacets = null;
  const tab = root?.querySelector("[data-lasche]");
  const panel = root?.querySelector("[data-facets]");
  if (!tab || !panel) return;
  leaveFacets = new AbortController();
  const { signal } = leaveFacets;
  const head = tab.parentElement;
  const track = head.querySelector(".segments:not(.views)");
  const list = panel.querySelector("[data-facet-list]");
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");

  // Hang the tab below the chosen grouping; open, it reaches down into the window.
  const place = () => {
    const box = head.getBoundingClientRect();
    const rail = track.getBoundingClientRect();
    const chosen = track.querySelector("[aria-current]").getBoundingClientRect();
    // Two by two on phones: a choice in the upper row has no edge below it, so the tab takes the whole switch.
    const wide = rail.bottom - chosen.bottom > 8;
    const ends = { left: !wide && chosen.left - rail.left < 6, right: !wide && rail.right - chosen.right < 6 };
    const left = (wide ? rail.left + 24 : ends.left ? rail.left : chosen.left) - box.left;
    const width = (wide ? rail.right - 24 : ends.right ? rail.right : chosen.right) - box.left - left;
    // Anchored on the right: until the next placement, a resize cannot push the page wider.
    tab.style.right = `${box.width - left - width}px`;
    tab.style.width = `${width}px`;
    tab.style.top = `${rail.bottom - box.top - 1}px`;
    tab.style.height = facetsOpen ? `${box.bottom - rail.bottom + parseFloat(getComputedStyle(panel).marginTop) + 2}px` : "";
    for (const [side, flush] of Object.entries(ends)) {
      tab.classList.toggle(`flush-${side}`, flush);
      track.classList.toggle(`flush-${side}`, flush);
      const edge = flush && Math.abs(box[side] - rail[side]) < 2; // the window ends here too
      tab.classList.toggle(`edge-${side}`, edge);
      panel.classList.toggle(`flush-${side}`, edge);
    }
  };
  const fade = () => list.classList.toggle("more", list.scrollTop + list.clientHeight < list.scrollHeight - 2);
  const show = (open) => {
    facetsOpen = open;
    tab.classList.toggle("open", open);
    tab.setAttribute("aria-expanded", open);
  };
  const toggle = () => {
    for (const running of panel.getAnimations()) running.cancel();
    const open = !facetsOpen;
    show(open);
    panel.hidden = false;
    panel.inert = !open;
    place();
    fade();
    const full = getComputedStyle(panel);
    const frames = [
      { height: "0px", paddingTop: "0px", paddingBottom: "0px", marginTop: "8px", opacity: 0 },
      { height: full.height, paddingTop: full.paddingTop, paddingBottom: full.paddingBottom, marginTop: full.marginTop, opacity: 1 },
    ];
    const run = panel.animate(open ? frames : frames.reverse(), { duration: still.matches ? 0 : 380, easing: "cubic-bezier(.22, .8, .24, 1)" });
    if (!open) run.finished.then(() => { panel.hidden = true; }).catch(() => {});
  };
  toggleFacets = toggle;

  tab.hidden = false;
  if (facetsOpen) {
    show(true);
    panel.hidden = false;
    fade();
  }
  place();
  tab.addEventListener("click", toggle, { signal });
  list.addEventListener("scroll", fade, { signal, passive: true });
  panel.addEventListener("click", (event) => {
    const link = event.target.closest("a[href^='#']");
    if (!link || event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    const target = root.querySelector(link.getAttribute("href"));
    for (const other of list.querySelectorAll("[aria-current]")) other.removeAttribute("aria-current");
    link.setAttribute("aria-current", "true");
    for (const other of root.querySelectorAll(".landed")) other.classList.remove("landed");
    target.classList.add("landed");
    target.scrollIntoView({ behavior: still.matches ? "auto" : "smooth", block: "start" });
    if (!event.detail) {
      target.tabIndex = -1;
      target.focus({ preventScroll: true });
    }
    window.setTimeout(() => target.classList.remove("landed"), 2500);
  }, { signal });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !facetsOpen) return;
    // Safari leaves the focus on the page after a click.
    const at = document.activeElement;
    if (at !== document.body && !panel.contains(at) && !head.contains(at)) return;
    toggle();
    tab.focus();
  }, { signal });
  const resized = new ResizeObserver(() => { place(); fade(); });
  resized.observe(head);
  resized.observe(track); // the web font changes its width only
  signal.addEventListener("abort", () => resized.disconnect());
  // Fetch the first pictures while nothing else is going on, so the window opens complete.
  (window.requestIdleCallback ?? ((run) => window.setTimeout(run, 500)))(() => {
    for (const img of [...panel.querySelectorAll("img")].slice(0, 30)) new Image().src = img.getAttribute("src");
  });
};
setupFacets(document.querySelector("[data-results]"));

// Overview on the desktop: the heading of the current group stays at the top, and a miniature of the list in
// the margin (one mark per entry, one line per row of cards) shows where one is and jumps (docs/styleguide.md).
let leaveRail = new AbortController();
const setupRail = (root) => {
  leaveRail.abort();
  const rail = root?.querySelector("[data-rail]");
  const list = root?.querySelector("[data-grid], .hits");
  if (!rail || !list) return;
  leaveRail = new AbortController();
  const { signal } = leaveRail;
  const desktop = window.matchMedia("(min-width: 861px) and (hover: hover) and (pointer: fine)");
  const top = rail.querySelector(".rail-top");
  const groups = [];
  for (const item of list.children) {
    if (item.matches(".group")) groups.push({ head: item, cards: [], cells: [] });
    else if (!item.matches(".drawer")) groups.at(-1)?.cards.push(item);
  }
  if (!groups.length) return;
  const make = (tag, name, parent, text = "") => {
    const element = document.createElement(tag);
    element.className = name;
    element.textContent = text;
    parent.append(element);
    return element;
  };
  for (const group of groups) {
    group.name = group.head.querySelector("h2").textContent.trim();
    group.link = make("a", "rail-group", rail);
    group.link.href = `#${group.head.id}`;
    group.link.tabIndex = -1;
    group.link.setAttribute("aria-label", `${group.name}, ${group.head.querySelector(".kicker").textContent.trim()}`);
    group.label = make("span", "rail-name", group.link, group.name); // the number shows as marks
    group.cells = group.cards.map(() => make("span", "rail-cell", group.link));
  }
  let current = groups[0];
  current.link.tabIndex = 0; // one stop for the keyboard, the arrow keys go on

  // A copy of the current strip, fixed at the top. Sticky strips inside the grid would pile up, and a jump
  // back to one of them would not move.
  const stuck = make("div", "stuck group", root);
  stuck.setAttribute("aria-hidden", "true");
  stuck.hidden = true;
  let pinned = null;
  stuck.addEventListener("mousedown", (event) => event.preventDefault()); // hidden from screen readers: no focus
  signal.addEventListener("abort", () => stuck.remove());
  const pin = () => {
    const inset = parseFloat(getComputedStyle(stuck).paddingTop);
    // Passed: the strip has reached the place where its copy shows it.
    const index = groups.findLastIndex((group) => group.head.getBoundingClientRect().top <= inset + .5);
    const box = list.getBoundingClientRect();
    stuck.hidden = !desktop.matches || index < 0 || box.bottom <= 0;
    if (stuck.hidden) return;
    if (pinned !== groups[index]) {
      pinned = groups[index];
      stuck.replaceChildren(...[...pinned.head.children].map((child) => child.cloneNode(true)));
      for (const link of stuck.querySelectorAll("a")) link.tabIndex = -1;
    }
    const bleed = parseFloat(getComputedStyle(stuck).paddingLeft); // covers the rims of the cards too
    stuck.classList.toggle("landed", pinned.head.classList.contains("landed"));
    stuck.style.left = `${box.left - bleed}px`;
    stuck.style.width = `${box.width + 2 * bleed}px`;
    // The next strip, or the end of the list, pushes it out.
    const next = groups[index + 1] ? groups[index + 1].head.getBoundingClientRect().top - inset : box.bottom;
    stuck.style.translate = `0 ${Math.min(0, next - stuck.offsetHeight)}px`;
  };

  const landing = new MutationObserver(pin); // the mark of a jump comes and goes without a scroll
  for (const group of groups) landing.observe(group.head, { attributeFilter: ["class"] });
  signal.addEventListener("abort", () => landing.disconnect());

  // Marks and lines: rebuilt when the list or the window changes its size.
  const layout = () => {
    pin();
    rail.hidden = !desktop.matches || groups.length < 2 || document.documentElement.scrollHeight < window.innerHeight * 4;
    if (rail.hidden) return;
    for (const group of groups) {
      group.rows = [];
      group.cards.forEach((card, index) => {
        const row = group.rows.at(-1);
        if (row && row.at(-1).card.offsetTop === card.offsetTop) row.push({ card, cell: group.cells[index] });
        else group.rows.push([{ card, cell: group.cells[index] }]);
      });
    }
    const rows = groups.reduce((sum, group) => sum + group.rows.length, 0);
    const columns = Math.max(...groups.flatMap((group) => group.rows.map((row) => row.length)));
    rail.style.setProperty("--cells", `${columns * 6 - 2}px`);
    // A line per row and 16px between groups, so one entry still makes 24px; squeezed if the window is low.
    const scale = Math.min(1, (window.innerHeight - 120) / (rows * 8 + groups.length * 16));
    const pitch = 8 * scale;
    const space = 16 * scale;
    let y = 28; // below "to the top"
    for (const group of groups) {
      group.top = y;
      group.height = group.rows.length * pitch + space;
      group.link.style.top = `${y}px`;
      group.link.style.height = `${group.height}px`;
      const mark = Math.max(1.5, Math.min(3, pitch * .45));
      group.rows.forEach((row, line) => row.forEach(({ cell }, column) => {
        cell.style.right = `calc(var(--inset) + ${(columns - 1 - column) * 6}px)`;
        cell.style.top = `${space / 2 + line * pitch + (pitch - mark) / 2}px`;
        cell.style.height = `${mark}px`;
      }));
      group.label.style.top = `${group.height / 2 - 9}px`; // half its line height
      y += group.height;
    }
    rail.style.height = `${y}px`;
    // A name needs 18px. Where they do not all fit, larger groups come first; the rest show under the pointer.
    const tight = groups.some((group) => group.height < 18);
    const taken = [];
    for (const group of [...groups].sort((a, b) => b.cards.length - a.cards.length)) {
      const at = group.top + group.height / 2;
      const free = !tight || (group.cards.length > 1 && taken.every((other) => Math.abs(other - at) >= 20));
      group.link.classList.toggle("thin", !free);
      if (free) taken.push(at);
    }
    // Open, it is just as wide as the longest name it shows needs.
    const names = [top, ...groups.map((group) => group.link).filter((link) => !link.classList.contains("thin"))];
    const widest = Math.max(...names.map((link) => link.querySelector(".rail-name").offsetWidth));
    rail.style.setProperty("--open", `${widest + columns * 6 - 2 + 38}px`); // 24px before, 10px and 4px after
    update();
  };

  // What is in the window lights up.
  const update = () => {
    if (rail.hidden) return;
    const height = window.innerHeight;
    let now = groups[0];
    for (const group of groups) {
      if (group.head.getBoundingClientRect().top < Math.min(height * .4, 120)) now = group;
      for (const row of group.rows) {
        const box = row[0].card.getBoundingClientRect();
        const seen = Math.min(height, box.bottom) - Math.max(0, box.top) > Math.min(box.height, height) * .35;
        for (const { cell } of row) cell.classList.toggle("in", seen);
      }
    }
    // At the end of the page the last group may never reach the upper part of the window.
    if (window.scrollY + height >= document.documentElement.scrollHeight - 2) now = groups.at(-1);
    if (now !== current && !rail.contains(document.activeElement)) {
      current.link.tabIndex = -1;
      now.link.tabIndex = 0;
      current = now;
    }
    for (const group of groups) {
      if (group === now) group.link.setAttribute("aria-current", "location");
      else group.link.removeAttribute("aria-current");
    }
    rail.classList.toggle("away", window.scrollY > height * .8);
  };

  // Opens with a short delay, so that passing by on the way to the scrollbar does not.
  let waiting = 0;
  const open = (on, delay = 0) => {
    window.clearTimeout(waiting);
    waiting = window.setTimeout(() => rail.classList.toggle("open", on), delay);
  };
  // The entry aimed at takes the room it needs: neighbours' names that its row would cut into make way.
  const middle = (link) => link.offsetTop + link.offsetHeight / 2;
  const clear = (aim) => {
    for (const link of rail.querySelectorAll("a")) {
      link.classList.toggle("covered", Boolean(aim) && link !== aim && Math.abs(middle(link) - middle(aim)) < 21);
    }
  };
  rail.addEventListener("pointerover", (event) => clear(event.target.closest("a")), { signal });
  rail.addEventListener("pointerleave", () => clear(null), { signal });
  rail.addEventListener("focusin", (event) => clear(event.target.matches(":focus-visible") ? event.target : null), { signal });
  rail.addEventListener("focusout", () => clear(null), { signal });
  rail.addEventListener("pointerenter", () => open(true, 120), { signal });
  rail.addEventListener("pointerleave", () => { if (!rail.querySelector(":focus-visible")) open(false, 200); }, { signal });
  rail.addEventListener("focusin", (event) => {
    for (const link of rail.querySelectorAll("a")) link.tabIndex = link === event.target ? 0 : -1;
    if (event.target.matches(":focus-visible")) open(true);
  }, { signal });
  rail.addEventListener("focusout", (event) => {
    if (rail.contains(event.relatedTarget)) return;
    open(false);
    for (const link of rail.querySelectorAll("a")) link.tabIndex = -1;
    current = groups.find((group) => group.link.hasAttribute("aria-current")) ?? current;
    current.link.tabIndex = 0;
  }, { signal });
  rail.addEventListener("keydown", (event) => {
    const links = [top, ...groups.map((group) => group.link)];
    const at = links.indexOf(event.target);
    const next = { ArrowUp: at - 1, ArrowDown: at + 1, Home: 0, End: links.length - 1 }[event.key];
    if (next === undefined || at < 0) return;
    event.preventDefault();
    links[Math.max(0, Math.min(links.length - 1, next))].focus();
  }, { signal });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") open(false); }, { signal });
  // Plain links: the browser jumps, and "back" returns. Only the strip is marked like after the window.
  rail.addEventListener("click", (event) => {
    const group = groups.find((each) => each.link === event.target.closest("a"));
    if (!group || event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    for (const other of list.querySelectorAll(".landed")) other.classList.remove("landed");
    group.head.classList.add("landed");
    window.setTimeout(() => group.head.classList.remove("landed"), 2500);
  }, { signal });
  window.addEventListener("scroll", () => {
    pin();
    update();
  }, { signal, passive: true });
  window.addEventListener("resize", layout, { signal });
  desktop.addEventListener("change", layout, { signal });
  const resized = new ResizeObserver(layout);
  resized.observe(list);
  resized.observe(root); // the selection window moves the list without resizing it
  signal.addEventListener("abort", () => resized.disconnect());
};
setupRail(document.querySelector("[data-results]"));

// Overview: search word and filters take effect at once; the address follows, so it can be shared.
const filters = document.querySelector("[data-filters]");
if (filters) {
  const form = document.getElementById("search");
  const results = document.querySelector("[data-results]");
  const toggle = document.querySelector("[data-filter-toggle]");
  const opened = filters.querySelector("[data-filter-open]");
  const fields = [...filters.querySelectorAll("select, input[type=checkbox]")];
  let request = new AbortController();
  let timer = 0;

  const address = () => {
    const query = new URLSearchParams([...new FormData(form)].filter(([, value]) => value.trim()));
    return `${form.action}${query.size ? `?${query}` : ""}`;
  };
  let shown = window.location.pathname + window.location.search;
  // Going back over a jump within the page must not bring back the address of earlier results.
  window.addEventListener("popstate", () => {
    if (window.location.pathname + window.location.search !== shown) window.history.replaceState(null, "", shown + window.location.hash);
  });
  const remember = () => {
    window.history.replaceState(null, "", address());
    shown = window.location.pathname + window.location.search;
    // The language buttons lead back to this address.
    document.querySelector(".language [name=next]").value = window.location.pathname + window.location.search;
  };

  // `ready` holds the new results back until a running animation has ended.
  const update = async (ready) => {
    window.clearTimeout(timer);
    request.abort(); // only the last change counts
    request = new AbortController();
    const { signal } = request;
    const active = fields.filter((field) => (field.type === "checkbox" ? field.checked : field.value)).length;
    toggle.querySelector("[data-filter-count]").textContent = active || "";
    filters.querySelector("[data-filter-reset]").hidden = !active;
    remember();
    try {
      const response = await fetch(address(), { headers: { "X-Fragment": "1" }, cache: "no-store", signal });
      if (!response.ok) throw new Error(response.status);
      const next = document.createElement("template");
      next.innerHTML = await response.text(); // our own, server-escaped fragment
      await ready;
      if (signal.aborted) return;
      // Pictures that stay are moved over, so they do not flicker.
      const known = new Map([...results.querySelectorAll("img")].filter((img) => !img.closest(".drawer")).map((img) => [img.getAttribute("src"), img]));
      for (const img of next.content.querySelectorAll("img")) {
        const old = known.get(img.getAttribute("src"));
        if (!old) continue;
        img.replaceWith(old);
        known.delete(old.getAttribute("src")); // grouped by tag, a picture can appear twice
      }
      results.replaceChildren(next.content);
      setupGrid(results.querySelector("[data-grid]"));
      setupFacets(results);
      setupRail(results);
      filters.parentElement.querySelector("[data-filter-status]").textContent =
        results.querySelector("[data-count]")?.textContent ?? "";
    } catch {
      if (!signal.aborted) window.location.assign(address());
    }
  };

  toggle.addEventListener("click", (event) => {
    if (event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    const open = filters.classList.toggle("open");
    toggle.setAttribute("aria-expanded", open);
    opened.disabled = !open;
    remember();
  });
  for (const field of fields) field.addEventListener("change", () => update());

  // Move the mark from the old choice to the new one.
  const slide = (choice) => {
    const current = choice.parentElement.querySelector("[aria-current]");
    if (current === choice) return null;
    const from = current.getBoundingClientRect();
    const to = choice.getBoundingClientRect();
    current.removeAttribute("aria-current");
    choice.setAttribute("aria-current", "true");
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return null;
    const box = (left, top, width) => ({ left: `${left - 1}px`, top: `${top - 1}px`, width: `${width + 2}px`, right: "auto" });
    return choice.animate(
      [box(from.left - to.left, from.top - to.top, from.width), box(0, 0, to.width)],
      { duration: 280, easing: "cubic-bezier(.22, .8, .24, 1)", pseudoElement: "::before" },
    ).finished.catch(() => {}); // cancelled when another change replaces the switch
  };
  results.addEventListener("click", async (event) => {
    const choice = event.target.closest(".segments [data-value]");
    if (!choice || event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    const { name, value } = choice.dataset;
    // The chosen grouping opens and closes its window, like the tab below it.
    if (name === "gruppe" && choice.hasAttribute("aria-current") && toggleFacets) {
      toggleFacets();
      return;
    }
    const field = results.querySelector(`[data-field="${name}"]`);
    field.value = value;
    field.disabled = value === choice.parentElement.dataset.default; // stays out of the address
    await update(slide(choice));
    // Only after the keyboard: Safari would draw a focus ring around a clicked link.
    if (!event.detail) results.querySelector(`[data-name="${name}"][data-value="${value}"]`)?.focus({ preventScroll: true });
  });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    update();
  });
  form.querySelector("[name=q]").addEventListener("input", () => {
    window.clearTimeout(timer);
    timer = window.setTimeout(update, 250);
  });
  // Lift the search, keep filters and grouping.
  results.addEventListener("click", (event) => {
    if (!event.target.closest("[data-search-clear]") || event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    const field = form.querySelector("[name=q]");
    field.value = "";
    const view = results.querySelector('[data-field="ansicht"]');
    if (view) view.disabled = true;
    if (!event.detail) field.focus(); // the link disappears under the keyboard
    update();
  });
  document.addEventListener("click", (event) => {
    if (!event.target.closest("[data-filter-reset]")) return;
    event.preventDefault();
    for (const field of fields) {
      if (field.type === "checkbox") field.checked = false;
      else field.value = "";
    }
    // The link disappears; keep the keyboard in the filter area.
    (fields[0] ?? toggle).focus();
    update();
  });
}

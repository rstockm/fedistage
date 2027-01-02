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
  const sharing = player.querySelector("[data-sharing]");
  const sheet = sharing.querySelector(".sheet");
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
      setKeys(next);
      setCopy(next);
      replaceSide(side, next);
      // The panel keeps its element, so it stays as it is while its content changes.
      sheet.replaceChildren(...page.querySelector(".viewer [data-sharing] .sheet").childNodes);
      setCopy(sheet);
      sheet.inert = false;
      document.title = page.title;
      document.querySelector("link[rel=canonical]").href = page.querySelector("link[rel=canonical]").href;
      retarget();
    } catch {
      if (!signal.aborted) window.location.assign(address(here, current));
    }
  };

  // The videos of the talk are the same on every slide. Their element stays where it is, because a frame
  // that is moved or replaced starts over; everything around it comes from the new slide.
  const replaceSide = (side, next) => {
    const kept = side.querySelector("#material .videos");
    const card = next.querySelector("#material");
    const fresh = card?.querySelector(".videos");
    if (!fresh) return side.replaceWith(next);
    const which = (list) => [...(list?.children ?? [])].map((item) => item.dataset.video).join(" ");
    // A video linked in the meantime: only a freshly loaded page is allowed to frame it.
    if (which(kept) !== which(fresh)) return window.location.reload();
    const about = fresh.querySelectorAll("[data-about]");
    kept.querySelectorAll("[data-about]").forEach((old, index) => old.replaceWith(about[index]));
    const section = kept.closest("#material");
    section.querySelector("[data-rest]").replaceWith(card.querySelector("[data-rest]"));
    card.remove();
    while (section.nextSibling) section.nextSibling.remove();
    section.after(...next.childNodes);
    side.inert = false;
  };

  player.slides = slides;
  player.position = () => current - 1;
  const mark = () => {
    folio.textContent = current;
    scrub.value = current;
    pictures.forEach((img, index) => img.parentElement.setAttribute("aria-hidden", index !== current - 1));
    player.dispatchEvent(new Event("slide"));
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
    // What still shows the previous slide must not be used: posting the slide would take the wrong one.
    request.abort();
    document.querySelector(".viewer .side").inert = true;
    sheet.inert = true;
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
    if (document.querySelector(":popover-open:is(:not(#person), :focus-within)")) return; // a large QR code is on show, or an account in use
    if (sharing.open) { // the keys belong to the panel, the slide stays
      if (event.key === "Escape") sharing.open = false;
      return;
    }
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

// A talk on the phone: scrolling down, the slide shrinks into a bar with the sections of the page, and grows back on
// the way up. Its place follows from the scroll position alone, so it stops and turns with the finger. The movement is
// in app.css, tied to the scroll position by the browser itself; here are only its measures. Older browsers get --way.
const sections = document.querySelector("[data-talknav]");
if (player && sections) {
  const phone = window.matchMedia("(max-width: 640px)");
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  const stage = player.querySelector("[data-stage]");
  const viewer = player.closest(".viewer");
  const flyer = sections.querySelector(".flyer");
  const strip = flyer.firstElementChild; // moves sideways with the stage
  const rest = sections.querySelector(".rest"); // drawn sharp at its small size, over the scaled flyer
  const tied = CSS.supports("animation-timeline: scroll(root)");
  const images = new Map(); // the slide on show and its neighbours, by position
  const list = sections.querySelector(".talknav-links");
  const back = list.querySelector(".to-slide");
  const small = { left: 12, top: 11, height: 30 }; // in the bar, 52px high
  const links = [...document.querySelectorAll("[data-part]")].map((part) => {
    const link = document.createElement("a");
    link.href = `#${part.id}`;
    link.textContent = part.dataset.part;
    list.append(link);
    return link;
  });
  let marked = null;
  let tapped = null;
  let start = 0;
  let path = 0; // how far the page scrolls until the slide is in the bar; 0: no bar
  const measure = () => {
    sections.hidden = !phone.matches;
    const box = stage.getBoundingClientRect();
    path = phone.matches && !player.classList.contains("full") ? Math.max(0, box.height - small.top - small.height) : 0;
    if (path) {
      // The slide fills what the page leaves of it: its lower edge stays on the controls below.
      start = box.top + window.scrollY;
      const end = small.height / box.height;
      const measures = {
        "--from": `${start}px`, "--to": `${start + path}px`, "--end": end,
        "--left": `${box.left}px`, "--wide": `${box.width}px`, "--high": `${box.height}px`,
      };
      for (const [name, value] of Object.entries(measures)) viewer.style.setProperty(name, value);
      rest.style.width = `${box.width * end}px`;
      back.style.width = `${Math.max(44, small.left + box.width * end + 6)}px`;
    }
    update();
  };
  const sideways = () => { strip.style.transform = `translateX(${-stage.scrollLeft}px)`; };
  const update = () => {
    const way = path ? Math.max(0, Math.min(1, (window.scrollY - start) / path)) : 0;
    const ready = path > 0 && images.get(player.position())?.naturalWidth > 0;
    document.body.classList.toggle("flying", ready && !calm.matches && (tied || way > 0));
    if (!tied) sections.style.setProperty("--way", way);
    sections.classList.toggle("on", way === 1);
    if (!path) return;
    // Looked up anew: paging replaces the side column.
    // At the end of the page a short last section cannot reach the top.
    const ended = window.scrollY > 0 && window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2;
    if (!ended) tapped = null;
    const reached = ended ? tapped ?? links.at(-1)
      : links.findLast((link) => document.querySelector(link.hash).getBoundingClientRect().top <= 72);
    if (reached === marked) return;
    marked?.removeAttribute("aria-current");
    reached?.setAttribute("aria-current", "location");
    marked = reached;
    list.scrollLeft = reached ? reached.offsetLeft - (list.clientWidth - reached.offsetWidth) / 2 : 0; // narrow phones
  };
  const picture = () => {
    if (!phone.matches) return;
    const now = player.position();
    for (const [n, image] of images) {
      if (Math.abs(n - now) < 2) continue;
      image.remove();
      images.delete(n);
    }
    for (const n of [now, now + 1, now - 1]) {
      if (images.has(n) || !player.slides[n]) continue;
      const image = new Image();
      image.alt = "";
      image.style.left = `${n * 100}%`;
      image.addEventListener("load", update);
      image.src = player.slides[n].src;
      images.set(n, image);
      strip.append(image);
    }
    rest.src = player.slides[now].src;
    sideways();
    measure();
  };
  list.addEventListener("click", (event) => {
    tapped = links.find((link) => link === event.target) ?? null;
    if (tapped) window.requestAnimationFrame(update); // the page may already be at its end
  });
  back.addEventListener("click", (event) => {
    event.preventDefault();
    window.scrollTo({ top: 0, behavior: calm.matches ? "auto" : "smooth" });
    player.tabIndex = -1; // the link disappears on the way
    player.focus({ preventScroll: true });
  });
  player.addEventListener("slide", picture);
  window.addEventListener("scroll", update, { passive: true });
  stage.addEventListener("scroll", sideways, { passive: true });
  const sizes = new ResizeObserver(() => { sideways(); measure(); });
  sizes.observe(document.body);
  sizes.observe(stage);
  phone.addEventListener("change", () => { picture(); measure(); });
  calm.addEventListener("change", update);
  picture();
}

function setCopy(root) {
  // The QR code unfolds below its symbol.
  for (const button of root.querySelectorAll("[data-unfold]")) {
    const code = root.querySelector(`#${button.dataset.unfold}`);
    button.hidden = false;
    code.hidden = true;
    button.addEventListener("click", () => {
      code.hidden = !code.hidden;
      button.setAttribute("aria-expanded", !code.hidden);
      if (!code.hidden) code.scrollIntoView({ block: "nearest" });
    });
  }
  for (const button of root.querySelectorAll("[data-copy]")) {
    button.hidden = false;
    button.addEventListener("click", async () => {
      const field = document.getElementById(button.dataset.copy);
      const status = (button.closest("[data-share]") ?? document).querySelector("[data-copy-status]");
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

// A video starts on the page only when asked for: until then nothing is loaded from its platform.
document.addEventListener("click", (event) => {
  const screen = event.target.closest(".videos a[data-embed]");
  if (!screen || event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  event.preventDefault();
  const frame = document.createElement("iframe");
  frame.className = "screen";
  frame.title = screen.dataset.title;
  frame.allow = "autoplay; fullscreen; picture-in-picture";
  frame.allowFullscreen = true;
  frame.sandbox = "allow-same-origin allow-scripts allow-popups allow-popups-to-escape-sandbox allow-forms allow-presentation";
  frame.referrerPolicy = "strict-origin-when-cross-origin"; // YouTube refuses players without a referrer
  frame.src = screen.dataset.embed;
  screen.replaceWith(frame);
  frame.focus();
});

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

// Account menu and share panel: close on Escape, on a click or focus elsewhere and once scrolled
// out of sight. The dimming needs this script, so it only appears with it.
for (const menu of document.querySelectorAll("[data-menu], [data-sharing]")) {
  menu.querySelector("[data-menu-close]").hidden = false;
  const panel = menu.querySelector(".menu, .sheet");
  menu.addEventListener("focusout", (event) => {
    if (event.relatedTarget && !menu.contains(event.relatedTarget)) menu.open = false;
  });
  // Opened above its button, the panel may start outside the window.
  menu.addEventListener("toggle", () => { if (menu.open) panel.scrollIntoView({ block: "nearest" }); });
  // A closed panel starts over: the QR code folds up again.
  menu.addEventListener("toggle", () => {
    if (!menu.open) menu.querySelector('[data-unfold][aria-expanded="true"]')?.click();
  });
  window.addEventListener("scroll", () => {
    const { top, bottom } = panel.getBoundingClientRect();
    if (menu.open && (bottom < 0 || top > window.innerHeight)) menu.open = false;
  }, { passive: true });
  document.addEventListener("click", (event) => {
    if (!menu.contains(event.target) || event.target.matches("[data-menu-close]")) menu.open = false;
  });
  menu.addEventListener("keydown", (event) => {
    // A large QR code on top closes first, by itself.
    if (event.key !== "Escape" || !menu.open || document.querySelector(":popover-open")) return;
    event.preventDefault();
    menu.open = false;
    menu.querySelector("summary").focus();
  });
}

// Fediverse accounts: pointing at one shows the display name and where to go; a click or tap keeps that open.
// One panel serves all links, also those that arrive later with a fragment.
const personPanel = document.getElementById("person");
if (personPanel?.showPopover) {
  const asSheet = window.matchMedia("(max-width: 560px), (orientation: landscape) and (max-height: 520px)");
  const part = (name) => personPanel.querySelector(`[data-person-${name}]`);
  const isOpen = () => personPanel.matches(":popover-open");
  let opener = null;
  let kept = false; // opened by a click, or in use: moving away does not close it
  let again = false; // the click is on the account whose panel it kept open
  let timer = 0;
  let waiting = null; // what the timer will do: a link to open, or "close"

  const plan = (next, run, delay) => {
    if (waiting === next) return;
    window.clearTimeout(timer);
    waiting = next;
    if (next) timer = window.setTimeout(() => { waiting = null; run(); }, delay);
  };
  const close = () => { if (isOpen()) personPanel.hidePopover(); };
  const place = () => {
    const link = opener.getBoundingClientRect();
    const { offsetWidth: width, offsetHeight: height } = personPanel;
    const right = document.documentElement.clientWidth - width - 12;
    const below = link.bottom + height + 12 <= window.innerHeight;
    personPanel.style.setProperty("--x", `${Math.max(12, Math.min(link.left - 8, right))}px`);
    personPanel.style.setProperty("--y", `${below ? link.bottom : Math.max(12, link.top - height)}px`);
  };
  const show = (link) => {
    plan(null);
    opener = link;
    const { person, known, url, talks } = link.dataset;
    part("acct").textContent = person;
    part("name").textContent = known;
    part("name").hidden = !known;
    part("url").href = url;
    part("talks").hidden = !talks;
    part("talks").href = talks;
    part("talks").querySelector("span").textContent =
      part("talks").dataset.label.replace("{name}", () => known || person);
    if (!isOpen()) personPanel.showPopover();
    place();
  };

  document.addEventListener("pointerover", (event) => {
    if (event.pointerType !== "mouse" || asSheet.matches || kept) return;
    const link = event.target.closest("a[data-person]");
    if (link && !(isOpen() && link === opener)) plan(link, () => show(link), 250);
    else if (link || personPanel.contains(event.target)) plan(null);
    else if (isOpen()) plan("close", close, 250);
    else plan(null);
  });
  document.addEventListener("pointerdown", (event) => {
    again = kept && isOpen() && event.target.closest("a[data-person]") === opener;
  }, true);
  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-person]");
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (again && event.detail) return close();
    show(link);
    kept = true;
    // By keyboard straight to the first row; otherwise the panel itself, so that Tab leads there.
    (event.detail ? personPanel : part("url")).focus({ preventScroll: true });
  });
  personPanel.addEventListener("click", (event) => { if (event.target === personPanel) close(); }); // the dimmed page
  personPanel.addEventListener("focusin", () => { kept = true; });
  personPanel.addEventListener("focusout", (event) => {
    if (event.relatedTarget && !personPanel.contains(event.relatedTarget)) close();
  });
  personPanel.addEventListener("toggle", (event) => {
    if (event.newState === "closed") kept = false;
  });
  // The panel stands at its link; a page that moves leaves it behind.
  window.addEventListener("scroll", () => {
    plan(null);
    if (!asSheet.matches) close();
  }, { passive: true });
  window.addEventListener("resize", () => { if (isOpen() && !asSheet.matches) close(); });
  window.addEventListener("pagehide", close); // "back" must not find it open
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
    if (event.key !== "Escape" || !open || document.querySelector("[data-menu][open], .touchrail.open, :popover-open")) return;
    if (event.target.closest("[data-facets], .heading.results, [data-rail], [data-grip]")) return; // closes that one instead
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
let moveFacets = null;
let leaveFacets = new AbortController();
const setupFacets = (root) => {
  leaveFacets.abort();
  toggleFacets = null;
  moveFacets = null;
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

  // Carry the tab along with the mark to the new choice; corners and joints change on the way.
  const parts = [
    [tab, null, ["right", "width"]],
    [tab, "::before", ["opacity"]],
    [tab, "::after", ["opacity"]],
    [track, null, ["borderBottomLeftRadius", "borderBottomRightRadius"]],
    [panel, null, ["borderTopLeftRadius", "borderTopRightRadius"]],
  ];
  const looks = () => parts.map(([element, pseudo, names]) => {
    const style = getComputedStyle(element, pseudo);
    return Object.fromEntries(names.map((name) => [name, style[name]]));
  });
  let moving = [];
  moveFacets = (timing) => {
    for (const run of moving) run.cancel();
    const from = looks();
    place();
    const to = looks();
    moving = parts.map(([element, pseudoElement], index) => element.animate([from[index], to[index]], { ...timing, pseudoElement }));
  };

  if (facetsOpen) {
    show(true);
    panel.hidden = false;
    fade();
  }
  place();
  tab.hidden = false; // only now: shown before, an open tab would grow anew after every switch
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
    if (event.key !== "Escape" || !facetsOpen || document.querySelector(".touchrail.open, :popover-open")) return;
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

// The page rail by touch: a grip at the edge shows while the page scrolls. Dragged along the edge, the names run
// along; over the names they stand still; letting go jumps. Tapped, the names stay open to scroll and tap.
let railOnLeft = false; // the edge the grip stands at: the one the thumb scrolls at
const setupGrip = (box, { groups, signal, groupAt, land, paint }) => {
  const PITCH = 44; // a name is a full target
  const grip = box.querySelector(".touch-grip");
  const names = box.querySelector(".touch-names");
  const inner = names.firstElementChild;
  const strip = box.querySelector(".touch-strip");
  const heat = strip.querySelector("canvas");
  const here = strip.querySelector(".touch-here");
  const links = [];
  let height = 0;
  let rest = 0; // the place in the list, where the grip stands
  let above = 0; // from the top of the window to the strip
  let offset = 0; // of the names while dragging
  let start = null; // of the gesture
  let dragged = false;
  let aimed = null; // the group that letting go leads to
  let fading = 0;
  const inward = (x) => (railOnLeft ? x : window.innerWidth - x); // from that edge

  box.classList.toggle("left", railOnLeft);
  const build = () => {
    for (const group of groups) {
      const link = document.createElement("a");
      link.href = `#${group.head.id}`;
      link.textContent = group.name;
      links.push(link);
    }
    inner.replaceChildren(...links);
  };
  const moving = () => {
    window.clearTimeout(fading);
    // Not before the list has reached the top: the account button lies there.
    const reached = groups[0].head.getBoundingClientRect().top <= above;
    box.classList.toggle("moving", reached);
    if (!reached) return;
    fading = window.setTimeout(() => box.classList.remove("moving"), 1600);
  };
  const hold = (y) => { // beside the strip only: above it lies the way to the top
    const half = grip.offsetHeight / 2;
    grip.style.translate = `0 ${above + Math.max(0, Math.min(height - 2 * half, y - half))}px`;
  };
  const slide = (value) => {
    offset = value;
    inner.style.translate = `0 ${value}px`;
  };
  const show = (open) => {
    box.classList.toggle("open", open);
    box.classList.remove("dragging");
    grip.setAttribute("aria-expanded", open);
    if (open) slide(0); // closing, the names stay where they are while they leave
    moving();
  };
  const aim = (group) => {
    if (aimed) links[aimed.index].classList.remove("aimed");
    aimed = group;
    if (group) links[group.index].classList.add("aimed");
  };

  const drag = (event) => {
    const y = Math.max(0, Math.min(height - .1, event.clientY - above));
    const across = inward(event.clientX) - inward(start.x) > Math.abs(event.clientY - start.y);
    start.x = event.clientX;
    start.y = event.clientY;
    hold(y);
    // The grip may be caught further in than the strip is wide: from there on, too, it first runs along the edge.
    const at = inward(event.clientX);
    start.free = Math.max(strip.offsetWidth, Math.min(start.free, at + 16));
    const over = at - start.free; // onto the names at rest: the panel may still be moving
    const inside = event.clientY >= above && event.clientY < above + height;
    if (at > strip.offsetWidth + names.offsetWidth) aim(null); // called off
    else if (over > 0) aim(inside && groups[Math.floor((event.clientY - above - offset) / PITCH)]);
    else if (!across || !aimed) { // on the way over to the names they already stand still
      const group = groupAt(y);
      if (groups.length * PITCH > height) slide(y - (group.index + Math.min(.999, (y - group.top) / group.height)) * PITCH);
      aim(group);
    }
  };
  const begin = () => {
    dragged = true;
    show(true);
    names.scrollTop = 0;
    box.classList.add("dragging");
  };
  const press = (event) => {
    if (start || event.button) return;
    start = { id: event.pointerId, x: event.clientX, y: event.clientY, free: inward(event.clientX) + 16 };
    dragged = false;
    event.currentTarget.setPointerCapture(event.pointerId);
    if (event.currentTarget !== strip) return;
    begin();
    drag(event);
  };
  const move = (event) => {
    if (start?.id !== event.pointerId) return;
    if (!dragged && Math.hypot(event.clientX - start.x, event.clientY - start.y) < 6) return; // still a tap
    if (!dragged) begin();
    drag(event);
  };
  const release = (event) => {
    if (start?.id !== event.pointerId) return;
    start = null;
    if (!dragged) return;
    window.setTimeout(() => { if (!start) dragged = false; }); // after the click that follows with a mouse only
    const group = event.type === "pointerup" ? aimed : null;
    aim(null);
    show(false);
    hold(rest);
    if (group) links[group.index].click(); // the browser jumps, and "back" returns
  };
  for (const area of [grip, strip]) {
    area.addEventListener("pointerdown", press, { signal });
    area.addEventListener("pointermove", move, { signal });
    area.addEventListener("pointerup", release, { signal });
    area.addEventListener("pointercancel", release, { signal });
  }
  grip.addEventListener("click", () => { // also from a keyboard or a screen reader, without the events above
    const after = dragged;
    dragged = false;
    if (after) return;
    const open = !box.classList.contains("open");
    show(open);
    const now = inner.querySelector("[aria-current]");
    if (open && now) names.scrollTop = links.indexOf(now) * PITCH - (names.clientHeight - PITCH) / 2;
  }, { signal });
  // Which thumb scrolls: where the finger went down counts, once it moves up or down. In the middle the edge stays.
  let touched = null;
  document.addEventListener("touchstart", (event) => {
    touched = event.touches.length === 1 && !box.contains(event.target) ? event.touches[0] : null;
    if (touched) touched = { x: touched.clientX, y: touched.clientY }; // iOS goes on changing the original
  }, { signal, passive: true });
  document.addEventListener("touchmove", (event) => {
    if (!touched) return;
    const across = Math.abs(event.touches[0].clientX - touched.x);
    const along = Math.abs(event.touches[0].clientY - touched.y);
    if (Math.max(across, along) < 4) return; // a tap that trembles
    const place = touched.x / window.innerWidth - .5;
    touched = null;
    if (across > along || Math.abs(place) <= .1) return;
    railOnLeft = place < 0;
    box.classList.toggle("left", railOnLeft);
  }, { signal, passive: true });
  box.addEventListener("click", (event) => {
    if (event.target === box) return show(false); // beside the names
    const link = event.target.closest("a");
    if (!link || event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    show(false); // the browser jumps
    const group = groups[links.indexOf(link)];
    if (group) land(group);
  }, { signal });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !box.classList.contains("open")) return;
    show(false);
    grip.focus();
  }, { signal });
  window.addEventListener("scroll", moving, { signal, passive: true });

  return {
    // Gives the groups their share of the strip; `arrange` then does so for the rows.
    draw(arrange) {
      if (!links.length) build();
      box.hidden = false;
      height = strip.clientHeight;
      above = strip.getBoundingClientRect().top;
      const roots = groups.reduce((sum, group) => sum + Math.sqrt(group.rows.length), 0);
      let y = 0;
      for (const group of groups) {
        group.top = y;
        group.height = height * Math.sqrt(group.rows.length) / roots;
        y += group.height;
      }
      arrange();
      paint(heat, 22, height, groups.length * 18 <= height);
      for (const group of groups) links[group.index].style.setProperty("--heat", group.heat);
    },
    update(now, y) {
      rest = y;
      here.style.top = `${Math.min(height - 4, y)}px`;
      if (!start || !dragged) hold(y);
      if (links[now.index].hasAttribute("aria-current")) return;
      inner.querySelector("[aria-current]")?.removeAttribute("aria-current");
      links[now.index].setAttribute("aria-current", "location");
    },
    hide() {
      box.hidden = true;
      if (box.classList.contains("open")) show(false);
    },
  };
};

// Overview: the heading of the current group stays at the top, and on the desktop a miniature of the list in
// the margin shows where one is and jumps: one mark per entry, one line per row of cards. Lists too long for
// that get a heat strip, and names that do not fit either a second gear (docs/styleguide.md).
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
    if (item.matches(".group")) groups.push({ head: item, cards: [], rows: [] });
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
  groups.forEach((group, index) => {
    group.index = index;
    group.name = group.head.querySelector("h2").textContent.trim();
    group.link = make("a", "rail-group", rail);
    group.link.href = `#${group.head.id}`;
    group.link.tabIndex = -1;
    group.link.setAttribute("aria-label", `${group.name}, ${group.head.querySelector(".kicker").textContent.trim()}`);
    group.label = make("span", "rail-name", group.link, group.name); // the number shows as marks
  });
  let current = groups[0];
  current.link.tabIndex = 0; // one stop for the keyboard, the arrow keys go on

  // For long lists: strip, marker and the names in second gear.
  const names = make("div", "rail-list", rail);
  const strip = make("div", "rail-strip", rail);
  strip.setAttribute("aria-hidden", "true"); // the names lead to every group
  const heat = make("canvas", "rail-heat", strip);
  const here = make("span", "rail-here", strip);
  const wedge = strip.appendChild(document.createElementNS("http://www.w3.org/2000/svg", "svg"));
  wedge.setAttribute("class", "rail-wedge");
  const shape = wedge.appendChild(document.createElementNS("http://www.w3.org/2000/svg", "path"));
  const aim = make("span", "rail-aim", strip);

  const ROW = 8; // one row of cards, and the room between two groups
  const SPACE = 16;
  const LEGIBLE = 3; // rows closer than this run together
  const NAME = 18; // height of a name, and its pitch in second gear
  const GEAR = 24;
  const START = 28; // below "to the top"
  let long = false; // enough for a map
  let stage = 1; // 1 marks, 2 heat strip, 3 heat strip and second gear
  let rows = [];
  let height = 0; // of all groups on the rail
  let space = 0; // between two groups
  let offset = 0; // of the names in second gear
  let drawn = "";

  // The last item that passes, or -1. The items are in order, so halving is enough.
  const last = (items, passes) => {
    let low = -1;
    let high = items.length - 1;
    while (low < high) {
      const middle = Math.ceil((low + high) / 2);
      if (passes(items[middle])) low = middle;
      else high = middle - 1;
    }
    return low;
  };
  // Places in the list are kept relative to its first strip, whose place is read afresh:
  // the filters above can move the whole list.
  const origin = () => groups[0].head.getBoundingClientRect().top;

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
    // Passed: the strip has reached the place where its copy shows it. Places are whole pixels, so look again.
    const from = origin();
    let index = last(groups, (group) => from + group.at <= inset + 2);
    if (index >= 0 && groups[index].head.getBoundingClientRect().top > inset + .5) index -= 1;
    const box = list.getBoundingClientRect();
    stuck.hidden = !(desktop.matches || long) || index < 0 || box.bottom <= 0;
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

  // Where every row lies in the list. Read here once; scrolling only compares numbers.
  const measure = () => {
    const zero = groups[0].head.offsetTop;
    rows = [];
    aimed = null; // the groups may have moved on the rail
    for (const group of groups) {
      group.at = group.head.offsetTop - zero;
      const cells = group.rows.flatMap((row) => row.cells);
      group.rows = [];
      for (const card of group.cards) {
        const at = card.offsetTop - zero;
        if (group.rows.at(-1)?.at !== at) group.rows.push({ group, at, tall: card.offsetHeight, cards: [], cells: [] });
        group.rows.at(-1).cards.push(card);
      }
      for (const row of group.rows) row.cells = cells.splice(0, row.cards.length);
      rows.push(...group.rows);
    }
  };

  // Marks and lines: rebuilt when the list or the window changes its size.
  const layout = () => {
    measure();
    // The address bar of a phone changes the height of the window: no flicker at the limit.
    const least = long && !desktop.matches ? 3.5 : 4;
    long = groups.length > 1 && document.documentElement.scrollHeight >= window.innerHeight * least;
    pin();
    rail.hidden = !desktop.matches || !long;
    if (desktop.matches || !long) touch.hide();
    else {
      space = 0;
      touch.draw(arrange);
      drawn = ""; // the rail in the margin shares the places
      update();
    }
    if (rail.hidden) return;
    const columns = Math.max(...groups.flatMap((group) => group.rows.map((row) => row.cards.length)));
    // An opening slide carpet moves the rows, but the rail stays the same.
    const key = [rows.length, columns, window.innerHeight, window.devicePixelRatio].join();
    if (key !== drawn) draw(columns);
    else arrange();
    drawn = key;
    update();
  };

  // Every row gets its share of its group on the rail.
  const arrange = () => {
    for (const group of groups) {
      group.rows.forEach((row, index) => {
        row.height = (group.height - space) / group.rows.length;
        row.top = group.top + space / 2 + index * row.height;
      });
    }
  };

  const draw = (columns) => {
    const focused = document.activeElement;
    // A line per row and 16px between groups, so one entry still makes 24px; squeezed if the window is low,
    // but never below the height of a name.
    const room = window.innerHeight - 120;
    const tall = (group, scale) => Math.max(NAME, (group.rows.length * ROW + SPACE) * scale);
    const fits = (scale) => groups.reduce((sum, group) => sum + tall(group, scale), 0) <= room;
    let scale = 1;
    while (scale * ROW >= LEGIBLE && !fits(scale)) scale -= .01;
    stage = scale * ROW >= LEGIBLE ? 1 : groups.length * NAME <= room ? 2 : 3;
    const width = stage === 1 ? columns * 6 - 2 : 22;
    // With marks the length tells the number. On the strip brightness does, so that small groups keep some length.
    const base = stage === 2 ? NAME : 0;
    const roots = groups.reduce((sum, group) => sum + Math.sqrt(group.rows.length), 0);
    space = stage === 1 ? SPACE * scale : 0;
    height = 0;
    for (const group of groups) {
      group.top = height;
      group.height = stage === 1
        ? tall(group, scale)
        : base + (room - base * groups.length) * Math.sqrt(group.rows.length) / roots;
      height += group.height;
    }
    arrange();
    rail.classList.toggle("geared", stage === 3);
    rail.classList.toggle("heated", stage > 1);
    strip.hidden = stage === 1;
    rail.style.height = `${START + height}px`;
    rail.style.setProperty("--cells", `${width}px`);
    const place = stage === 3 ? names : rail;
    if (groups[0].link.parentElement !== place) {
      if (stage === 3) names.append(...groups.map((group) => group.link));
      else names.before(...groups.map((group) => group.link));
    }
    for (const group of groups) {
      group.link.style.top = stage === 3 ? "" : `${START + group.top}px`;
      group.link.style.height = stage === 3 ? "" : `${group.height}px`;
      group.label.style.top = stage === 3 ? "" : `${group.height / 2 - 9}px`; // half its line height
    }
    if (stage === 1) mark(columns, scale);
    else {
      for (const row of rows) for (const cell of row.cells.splice(0)) cell.remove();
      paint(heat, width, height, stage === 2);
      for (const group of groups) group.link.style.setProperty("--heat", group.heat);
    }
    if (stage === 3) shift(0);
    if (names.contains(focused) || rail.contains(focused)) focused.focus({ preventScroll: true }); // moving the names drops it
    // Open, it is just as wide as the longest name it shows needs.
    const links = [top, ...groups.map((group) => group.link)];
    const widest = Math.max(...links.map((link) => link.querySelector(".rail-name").offsetWidth));
    rail.style.setProperty("--open", `${widest + width + (stage === 3 ? 58 : 38)}px`); // 24px before, 10px and 4px after
  };

  const mark = (columns, scale) => {
    const thick = Math.max(1.5, Math.min(3, ROW * scale * .45));
    for (const row of rows) {
      while (row.cells.length < row.cards.length) row.cells.push(make("span", "rail-cell", row.group.link));
      row.cells.forEach((cell, column) => {
        cell.style.right = `calc(var(--inset) + ${(columns - 1 - column) * 6}px)`;
        cell.style.top = `${row.top - row.group.top + (row.height - thick) / 2}px`;
        cell.style.height = `${thick}px`;
      });
    }
  };

  // Heat strip: a line of 2px every 3px, the brighter the more entries lie on its stretch.
  const paint = (heat, width, height, apart) => {
    const bins = new Array(Math.floor(height / 3)).fill(0);
    for (const group of groups) {
      const from = group.top / 3;
      const to = from + group.height / 3;
      for (let bin = Math.floor(from); bin < Math.min(bins.length, to); bin += 1) {
        bins[bin] += group.cards.length * (Math.min(to, bin + 1) - Math.max(from, bin)) / (to - from);
      }
    }
    // Where groups are long enough, a missing line tells them apart.
    const gaps = new Set(apart ? groups.slice(1).map((group) => Math.round(group.top / 3)) : []);
    const sharp = window.devicePixelRatio;
    heat.width = Math.round(width * sharp);
    heat.height = Math.round(height * sharp);
    heat.style.height = `${height}px`;
    const context = heat.getContext("2d");
    context.scale(sharp, sharp);
    context.fillStyle = getComputedStyle(heat).color;
    const curve = (share) => share ** 1.4;
    const most = Math.max(...bins);
    // The names repeat the brightness of their stretch.
    const densest = Math.max(...groups.map((group) => group.cards.length / group.height));
    for (const group of groups) group.heat = `${Math.round(100 * curve(group.cards.length / group.height / densest))}%`;
    bins.forEach((value, bin) => {
      if (gaps.has(bin)) return;
      context.globalAlpha = .2 + .8 * curve(value / most);
      context.fillRect(0, bin * 3, width, 2);
    });
  };

  // Where a height in the window lies on the rail.
  const place = (y, from) => {
    const index = Math.max(0, last(rows, (row) => from + row.at <= y));
    const row = rows[index];
    const step = (rows[index + 1]?.at ?? row.at + row.tall) - row.at;
    return row.top + row.height * Math.max(0, Math.min(1, (y - from - row.at) / step));
  };

  // What is in the window lights up.
  const update = () => {
    if (!long) return;
    const view = window.innerHeight;
    const from = origin();
    let now = groups[Math.max(0, last(groups, (group) => from + group.at < Math.min(view * .4, 120)))];
    // At the end of the page the last group may never reach the upper part of the window.
    if (window.scrollY + view >= document.documentElement.scrollHeight - 2) now = groups.at(-1);
    if (!desktop.matches) return touch.update(now, place(stuck.hidden ? 0 : stuck.offsetHeight, from));
    if (stage === 1) {
      for (const row of rows) {
        const seen = Math.min(view, from + row.at + row.tall) - Math.max(0, from + row.at) > Math.min(row.tall, view) * .35;
        for (const cell of row.cells) cell.classList.toggle("in", seen);
      }
    } else {
      const upper = place(stuck.hidden ? 0 : stuck.offsetHeight, from);
      const tall = Math.max(4, place(view, from) - upper);
      here.style.top = `${START + Math.min(height - tall, upper)}px`;
      here.style.height = `${tall}px`;
    }
    if (now !== current && !rail.contains(document.activeElement)) {
      current.link.tabIndex = -1;
      now.link.tabIndex = 0;
      current = now;
    }
    if (!now.link.hasAttribute("aria-current")) {
      rail.querySelector("[aria-current]")?.removeAttribute("aria-current");
      now.link.setAttribute("aria-current", "location");
    }
    rail.classList.toggle("away", window.scrollY > view * .8);
  };

  // Second gear: a section of the names. The wedge shows which part of the strip it spreads out.
  const shift = (value) => {
    offset = value;
    names.style.setProperty("--offset", `${offset}px`);
    const at = (y) => groups[Math.max(0, Math.min(groups.length - 1, Math.floor((y - offset) / GEAR)))];
    const first = at(0);
    const final = at(height);
    shape.setAttribute("d", `M0 0 L24 ${first.top} V${final.top + final.height} L0 ${height} Z`);
  };

  // By wheel and keyboard the names stop at both ends. After a very large group they can lie beyond that
  // already, to be beside the pointer; from there they only move back.
  const roll = (value) => shift(Math.max(Math.min(offset, height - groups.length * GEAR), Math.min(Math.max(offset, 0), value)));

  // Aiming at the strip in second gear: the names run along.
  let aimed = null; // the group that a click opens: it comes in whole pixels, which can mean another one
  const groupAt = (y) => groups[Math.max(0, last(groups, (group) => group.top <= y))];
  const unmark = () => rail.querySelector(".aimed")?.classList.remove("aimed");
  const point = (event) => {
    // On the way over to the names they already stand still.
    if (aimed && event.type === "pointermove" && event.movementX < -Math.abs(event.movementY)) return;
    const y = Math.max(0, Math.min(height - .1, event.clientY - aim.getBoundingClientRect().top));
    aimed = groupAt(y);
    shift(y - (aimed.index + Math.min(.999, (y - aimed.top) / aimed.height)) * GEAR);
    unmark();
    aimed.link.classList.add("aimed");
  };
  aim.addEventListener("pointerenter", point, { signal });
  aim.addEventListener("pointermove", point, { signal });
  aim.addEventListener("pointerleave", unmark, { signal });
  names.addEventListener("wheel", (event) => { // moves the names, not the page
    if (event.ctrlKey) return; // zooms
    event.preventDefault();
    roll(offset - event.deltaY * (event.deltaMode ? GEAR : 1));
  }, { signal, passive: false });

  aim.addEventListener("mousedown", (event) => event.preventDefault(), { signal }); // leaves the focus where it is

  // Opens with a short delay, so that passing by on the way to the scrollbar does not.
  let waiting = 0;
  const open = (on, delay = 0) => {
    window.clearTimeout(waiting);
    waiting = window.setTimeout(() => rail.classList.toggle("open", on), delay);
  };
  rail.addEventListener("pointerenter", () => open(true, 120), { signal });
  rail.addEventListener("pointerleave", () => { if (!rail.querySelector(":focus-visible")) open(false, 200); }, { signal });
  rail.addEventListener("focusin", (event) => {
    for (const link of rail.querySelectorAll("a")) link.tabIndex = link === event.target ? 0 : -1;
    if (!event.target.matches(":focus-visible")) return;
    const group = groups.find((each) => each.link === event.target);
    if (stage === 3 && group) {
      shift(0);
      roll(group.top + group.height / 2 - (group.index + .5) * GEAR);
    }
    open(true);
  }, { signal });
  rail.addEventListener("focusout", (event) => {
    if (rail.contains(event.relatedTarget)) return;
    if (!rail.matches(":hover")) open(false); // a jump takes the focus away, the pointer still aims
    for (const link of rail.querySelectorAll("a")) link.tabIndex = -1;
    current = groups.find((group) => group.link.hasAttribute("aria-current")) ?? current;
    current.link.tabIndex = 0;
  }, { signal });
  rail.addEventListener("keydown", (event) => {
    const links = [top, ...groups.map((group) => group.link)];
    const at = links.indexOf(event.target);
    const next = { ArrowUp: at - 1, ArrowDown: at + 1, Home: 0, End: links.length - 1, ...(stage > 1 && { PageUp: at - 10, PageDown: at + 10 }) }[event.key];
    if (next === undefined || at < 0) return;
    event.preventDefault();
    links[Math.max(0, Math.min(links.length - 1, next))].focus();
  }, { signal });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") open(false); }, { signal });
  // Only the strip of the group is marked, like after the window.
  const land = (group) => {
    for (const other of list.querySelectorAll(".landed")) other.classList.remove("landed");
    group.head.classList.add("landed");
    window.setTimeout(() => group.head.classList.remove("landed"), 2500);
  };
  const touch = setupGrip(root.querySelector("[data-grip]"), { groups, signal, groupAt, land, paint });
  // Names are plain links: the browser jumps, and "back" returns. A click on the strip presses the name.
  rail.addEventListener("click", (event) => {
    if (event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.target === aim) {
      if (!aimed) point(event);
      aimed.link.click();
      return;
    }
    const link = event.target.closest("a");
    // A click on a name is done with the rail; on the marks at the edge one goes on looking.
    if (link && event.detail && event.clientX <= link.querySelector(".rail-name").getBoundingClientRect().right) open(false);
    const group = groups.find((each) => each.link === link);
    if (group) land(group);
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
    const timing = { duration: 280, easing: "cubic-bezier(.22, .8, .24, 1)" };
    if (choice.dataset.name === "gruppe") moveFacets?.(timing);
    return choice.animate(
      [box(from.left - to.left, from.top - to.top, from.width), box(0, 0, to.width)],
      { ...timing, pseudoElement: "::before" },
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
    // The view stays out of the address by default; a chosen grouping is always named, years too.
    field.disabled = name !== "gruppe" && value === choice.parentElement.dataset.default;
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

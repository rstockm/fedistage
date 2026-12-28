"use strict";

// Player: arrow keys and swipe follow the ordinary links.
const follow = (selector) => {
  const link = document.querySelector(selector);
  if (link) window.location.assign(link.href);
};

document.addEventListener("keydown", (event) => {
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  if (event.target.closest("input, textarea, select, [contenteditable]")) return;
  if (event.key === "ArrowLeft") follow("[data-prev]");
  if (event.key === "ArrowRight") follow("[data-next]");
});

const stage = document.querySelector("[data-stage]");
if (stage) {
  let start = null;
  stage.addEventListener("touchstart", (event) => {
    start = event.touches.length === 1 ? event.touches[0] : null;
  }, { passive: true });
  stage.addEventListener("touchend", (event) => {
    if (!start || event.touches.length) return;
    // A zoomed page is being panned, not paged.
    if (window.visualViewport && window.visualViewport.scale > 1.01) return;
    const dx = event.changedTouches[0].clientX - start.clientX;
    const dy = event.changedTouches[0].clientY - start.clientY;
    start = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) follow(dx > 0 ? "[data-prev]" : "[data-next]");
  }, { passive: true });
}

for (const button of document.querySelectorAll("[data-copy]")) {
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

// One idempotency key per rendered form, so a double submit posts once.
const setKeys = (root) => {
  for (const input of root.querySelectorAll('input[name="key"]')) {
    input.value = window.crypto.randomUUID
      ? window.crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
  }
};
setKeys(document);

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

const poll = document.querySelector("[data-poll]");
if (poll) {
  const check = async () => {
    try {
      const response = await fetch(poll.dataset.poll);
      const { state } = await response.json();
      if (state !== "queued" && state !== "processing") {
        window.location.reload();
        return;
      }
    } catch {
      // Try again; the manual refresh link stays available.
    }
    window.setTimeout(check, 2500);
  };
  window.setTimeout(check, 2500);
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

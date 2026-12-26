// Nur fürs Mockup: Struktur und Akzent umschalten (merkt sich die Wahl in der Adresse).
const root = document.documentElement;
const state = new URLSearchParams(location.hash.slice(1));
function apply() {
  for (const key of ["texture", "accent"]) {
    const value = state.get(key) || root.dataset[key];
    root.dataset[key] = value;
    state.set(key, value);
    document.querySelectorAll(`[data-set="${key}"]`).forEach((b) => b.setAttribute("aria-pressed", String(b.value === value)));
  }
  history.replaceState(null, "", "#" + state);
  document.querySelectorAll("a[data-page]").forEach((a) => (a.href = a.dataset.page + "#" + state));
}
document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-set]");
  if (!button) return;
  state.set(button.dataset.set, button.value);
  apply();
});
apply();

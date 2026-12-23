// Runs before the page is drawn, so it never flashes the wrong colours.
// Follows the device until the button is used, then remembers that choice.
const device = matchMedia("(prefers-color-scheme: dark)");
let chosen = null;
try { chosen = localStorage.getItem("jobs.theme"); } catch {}

function applyTheme() {
  const dark = chosen ? chosen === "dark" : device.matches;
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  const button = document.getElementById("theme");
  if (button) button.textContent = dark ? "Light mode" : "Dark mode";
}

applyTheme();
device.addEventListener("change", applyTheme);
document.addEventListener("DOMContentLoaded", () => {
  applyTheme();
  document.getElementById("theme").onclick = () => {
    chosen = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("jobs.theme", chosen); } catch {}
    applyTheme();
  };
});

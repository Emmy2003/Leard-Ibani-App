// Apply the saved theme before first paint so there is no flash.
// Kept as a file (not inline) so the Content-Security-Policy can stay strict.
(function () {
  try {
    var mode = localStorage.getItem("learn-ibani:theme") || "system";
    var dark = mode === "dark" || (mode === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
  } catch (e) {}
})();

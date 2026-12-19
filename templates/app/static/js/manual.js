// Tab switching for manual.html. Kept in a static file (no inline handlers) so the
// Content-Security-Policy can stay at script-src 'self'.
document.addEventListener("DOMContentLoaded", () => {
  const buttons = document.querySelectorAll(".tab-btn[data-tab]");
  buttons.forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".tab-content").forEach((el) => el.classList.remove("active"));
      buttons.forEach((el) => el.classList.remove("active"));
      document.getElementById(button.dataset.tab).classList.add("active");
      button.classList.add("active");
    });
  });
});

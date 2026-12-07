(() => {
  const header = document.querySelector(".site-header");
  const toggle = header.querySelector(".menu-toggle");
  const navigation = header.querySelector(".site-nav");
  const narrowScreen = window.matchMedia("(max-width: 54rem)");

  function setMenuOpen(open) {
    toggle.setAttribute("aria-expanded", String(open));
    navigation.classList.toggle("is-open", open);
  }

  toggle.addEventListener("click", () => {
    setMenuOpen(toggle.getAttribute("aria-expanded") !== "true");
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && navigation.classList.contains("is-open")) {
      setMenuOpen(false);
      toggle.focus();
    }
  });

  document.addEventListener("click", (event) => {
    if (!header.contains(event.target)) setMenuOpen(false);
  });

  narrowScreen.addEventListener("change", () => setMenuOpen(false));
  window.addEventListener("pageshow", () => setMenuOpen(false));
  document.documentElement.classList.add("nav-ready");
})();

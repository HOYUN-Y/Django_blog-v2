(function () {
  "use strict";

  var root = document.documentElement;

  /* ── 테마 토글 ── */
  function toggleTheme() {
    var cur = root.getAttribute("data-theme") === "light" ? "light" : "dark";
    var next = cur === "light" ? "dark" : "light";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("site-theme", next); } catch (e) {}
  }
  ["pfThemeBtn", "pfThemeBtnM"].forEach(function (id) {
    var el = document.getElementById(id);
    if (el) el.addEventListener("click", toggleTheme);
  });

  /* ── 모바일 드로어 ── */
  var side = document.getElementById("pfSide");
  var scrim = document.getElementById("pfScrim");
  var burger = document.getElementById("pfBurger");
  function openDrawer() { side.classList.add("open"); scrim.classList.add("show"); }
  function closeDrawer() { side.classList.remove("open"); scrim.classList.remove("show"); }
  if (burger) burger.addEventListener("click", openDrawer);
  if (scrim) scrim.addEventListener("click", closeDrawer);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeDrawer(); });

  /* 내비/도트 클릭 시 부드럽게 스크롤 + 드로어 닫기 */
  function bindScroll(sel) {
    document.querySelectorAll(sel).forEach(function (el) {
      el.addEventListener("click", function (e) {
        var id = el.getAttribute("data-target") || (el.getAttribute("href") || "").replace("#", "");
        var target = document.getElementById(id);
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: "smooth", block: "start" });
          closeDrawer();
        }
      });
    });
  }
  bindScroll(".pf-nav-item");
  bindScroll(".pf-dot");

  /* ── 스크롤 스파이 ── */
  var navItems = Array.prototype.slice.call(document.querySelectorAll(".pf-nav-item"));
  var dots = Array.prototype.slice.call(document.querySelectorAll(".pf-dot"));
  var sections = navItems
    .map(function (n) { return document.getElementById(n.getAttribute("data-target")); })
    .filter(Boolean);

  function setActive(id) {
    navItems.forEach(function (n) {
      n.classList.toggle("active", n.getAttribute("data-target") === id);
    });
    dots.forEach(function (d) {
      d.classList.toggle("active", d.getAttribute("data-target") === id);
    });
  }

  if ("IntersectionObserver" in window && sections.length) {
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) setActive(en.target.id);
      });
    }, { rootMargin: "-45% 0px -50% 0px", threshold: 0 });
    sections.forEach(function (s) { spy.observe(s); });
  }

  /* ── 타이핑 효과 ── */
  var typeEl = document.getElementById("pfType");
  if (typeEl) {
    var text = typeEl.getAttribute("data-text") || "";
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce || !text) {
      typeEl.textContent = text;
    } else {
      var i = 0;
      (function tick() {
        typeEl.textContent = text.slice(0, i);
        if (i <= text.length) { i++; setTimeout(tick, 90); }
      })();
    }
  }

  /* ── 스킬 바 애니메이션 (뷰 진입 시) ── */
  var bars = Array.prototype.slice.call(document.querySelectorAll(".pf-bar span"));
  bars.forEach(function (b) { b.dataset.w = b.style.width; b.style.width = "0"; });
  if ("IntersectionObserver" in window && bars.length) {
    var barSpy = new IntersectionObserver(function (entries, obs) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          en.target.style.width = en.target.dataset.w;
          obs.unobserve(en.target);
        }
      });
    }, { threshold: 0.3 });
    bars.forEach(function (b) { barSpy.observe(b); });
  } else {
    bars.forEach(function (b) { b.style.width = b.dataset.w; });
  }
})();

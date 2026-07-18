/* ── Theme ── */
(function () {
  const saved = localStorage.getItem("site-theme");
  if (saved) document.documentElement.setAttribute("data-theme", saved);
  else document.documentElement.setAttribute("data-theme", "dark");
})();

document.addEventListener("DOMContentLoaded", function () {
  /* Sidebar mobile toggle */
  const burger = document.getElementById("burgerBtn");
  const sidebar = document.getElementById("sidebar");
  const scrim = document.getElementById("scrim");

  /* 드로어 탭 글자 자동 축소 — 라벨이 길어 폭을 넘치면 폰트를 줄인다 */
  function fitDrawerNav() {
    if (!sidebar) return;
    sidebar.querySelectorAll(".nav-item").forEach(function (item) {
      item.style.fontSize = "";
      var guard = 0;
      while (item.scrollWidth > item.clientWidth + 1 && guard < 14) {
        var cur = parseFloat(getComputedStyle(item).fontSize) || 15;
        if (cur <= 11) break;
        item.style.fontSize = (cur - 0.5) + "px";
        guard++;
      }
    });
  }

  function openSidebar() {
    sidebar && sidebar.classList.add("open");
    scrim && scrim.classList.add("show");
    fitDrawerNav();
  }
  function closeSidebar() {
    sidebar && sidebar.classList.remove("open");
    scrim && scrim.classList.remove("show");
  }

  const drawerClose = document.getElementById("drawerClose");
  burger && burger.addEventListener("click", openSidebar);
  scrim && scrim.addEventListener("click", closeSidebar);
  drawerClose && drawerClose.addEventListener("click", closeSidebar);
  /* 모바일 드로어: 메뉴/소셜 클릭 시 자동 닫기 */
  sidebar && sidebar.querySelectorAll(".nav-item, .social-btn").forEach(function (a) {
    a.addEventListener("click", closeSidebar);
  });
  /* Esc로 드로어 닫기 */
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") closeSidebar();
  });
  /* 열린 상태에서 회전/리사이즈 시 글자 재조정 */
  let fitTimer = null;
  window.addEventListener("resize", function () {
    clearTimeout(fitTimer);
    fitTimer = setTimeout(function () {
      if (sidebar && sidebar.classList.contains("open")) fitDrawerNav();
    }, 150);
  });

  /* Theme toggle */
  const themeBtn = document.getElementById("themeToggle");
  themeBtn && themeBtn.addEventListener("click", function () {
    const html = document.documentElement;
    const isDark = html.getAttribute("data-theme") === "dark";
    html.setAttribute("data-theme", isDark ? "light" : "dark");
    localStorage.setItem("site-theme", isDark ? "light" : "dark");
  });

  /* Entrance animations — only fire once real frames are painting */
  let r1 = 0, r2 = 0;
  r1 = requestAnimationFrame(function () {
    r2 = requestAnimationFrame(function () {
      document.documentElement.classList.add("anim-ready");
    });
  });

  /* Auto-dismiss toast messages */
  const toasts = document.querySelectorAll(".msg-toast");
  toasts.forEach(function (t) {
    setTimeout(function () { t.style.opacity = "0"; setTimeout(function () { t.remove(); }, 400); }, 3500);
  });

  /* Active nav highlight based on current path */
  const path = window.location.pathname;
  document.querySelectorAll(".nav-item").forEach(function (a) {
    if (a.getAttribute("href") === path) a.classList.add("active");
  });
});

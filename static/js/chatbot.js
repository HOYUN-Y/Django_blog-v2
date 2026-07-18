/* ── RAG 챗봇 플로팅 위젯 v3 ── */
(function () {
  const CHAT_API = "/chatbot/api/";
  const CHAT_PAGE = "/chatbot/";

  /* ── 모바일 판별 (CSS 640px 브레이크포인트와 일치) ── */
  function isMobile() {
    return window.matchMedia("(max-width: 640px)").matches;
  }

  /* ── 세션 스토리지 대화 유지 ── */
  function loadHistory() {
    try { return JSON.parse(sessionStorage.getItem("chat-history") || "[]"); } catch { return []; }
  }
  function saveHistory(h) {
    sessionStorage.setItem("chat-history", JSON.stringify(h.slice(-40)));
  }

  /* ── 관리자 설정(아바타·헤더 문구) 읽기 ── */
  const _root = document.getElementById("chatbot-root");
  const _cfg = _root ? _root.dataset : {};
  const AVATAR_HTML = _cfg.avatar
    ? `<img src="${_cfg.avatar}" alt="" style="width:100%;height:100%;object-fit:cover;border-radius:50%;display:block">`
    : "HR";
  const HEADER_TITLE = _cfg.title || "류호윤에게 물어보기";
  const HEADER_SUB = _cfg.subtitle || "RAG · 포트폴리오 기반 답변";

  /* ── HTML 구조 생성 ── */
  function buildWidget() {
    const wrap = document.createElement("div");
    wrap.id = "chat-widget";
    wrap.innerHTML = `
      <div class="chat-drag-hint">드래그로 이동</div>
      <button class="chat-fab" id="chatFab" aria-label="챗봇 열기">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
          <path d="M21 11.5a8.38 8.38 0 01-8.5 8.5 8.5 8.5 0 01-3.8-.9L3 21l1.9-5.7A8.38 8.38 0 014 11.5 8.5 8.5 0 0112.5 3 8.38 8.38 0 0121 11.5z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/>
        </svg>
        <span class="chat-badge" id="chatBadge" style="display:none">1</span>
      </button>
      <div class="chat-panel" id="chatPanel" role="dialog" aria-label="챗봇">
        <div class="chat-header" id="chatHeader">
          <div class="chat-header-info">
            <div class="chat-avatar">${AVATAR_HTML}</div>
            <div>
              <div class="chat-title">${escHtml(HEADER_TITLE)}</div>
              <div class="chat-sub">${escHtml(HEADER_SUB)}</div>
            </div>
          </div>
          <div style="display:flex;gap:6px">
            <button class="chat-icon-btn" id="chatClear" title="대화 초기화" aria-label="초기화">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none"><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
            </button>
            <button class="chat-icon-btn" id="chatClose" title="닫기" aria-label="닫기">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
            </button>
          </div>
        </div>
        <div class="chat-messages" id="chatMessages"></div>
        <input type="text" id="chatHp" name="website" class="hp-hidden" tabindex="-1" autocomplete="off" aria-hidden="true" />
        <div class="chat-input-row">
          <input id="chatInput" type="text" placeholder="무엇이든 물어보세요…" autocomplete="off" maxlength="300" />
          <button id="chatSend" aria-label="전송">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none"><path d="M4 12l16-8-6 16-3-7-7-1z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>
          </button>
        </div>
      </div>`;
    document.body.appendChild(wrap);
  }

  /* ── 메시지 렌더 ── */
  function renderMsg(role, text, sources) {
    const box = document.getElementById("chatMessages");
    const div = document.createElement("div");
    div.className = "chat-msg " + role;
    div.innerHTML = `<div class="chat-bubble">${escHtml(text)}</div>`;
    if (sources && sources.length) {
      const src = document.createElement("div");
      src.className = "chat-sources";
      src.textContent = "참고: " + sources.join(", ");
      div.appendChild(src);
    }
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  function renderTyping() {
    const box = document.getElementById("chatMessages");
    const div = document.createElement("div");
    div.className = "chat-msg bot";
    div.id = "typingIndicator";
    div.innerHTML = `<div class="chat-bubble chat-typing"><span></span><span></span><span></span></div>`;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
    return div;
  }

  function escHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/\n/g, "<br/>");
  }

  /* ── CSRF ── */
  function getCsrf() {
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? m[1] : "";
  }

  /* ── 메시지 전송 ── */
  async function sendMessage(question) {
    removeSuggestions();
    const history = loadHistory();
    renderMsg("user", question, null);
    history.push({ role: "user", text: question });
    saveHistory(history);
    const typing = renderTyping();
    try {
      const hp = document.getElementById("chatHp");
      const res = await fetch(CHAT_API, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": getCsrf() },
        body: JSON.stringify({ question, website: hp ? hp.value : "" }),
      });
      const data = await res.json();
      typing.remove();
      if (res.status === 429) {
        renderMsg("bot", data.error || "요청이 너무 많습니다. 잠시 후 다시 시도해주세요.", null);
        return;
      }
      const answer = data.answer || "답변을 가져오지 못했습니다.";
      renderMsg("bot", answer, data.sources || []);
      history.push({ role: "bot", text: answer });
      saveHistory(history);
    } catch {
      typing.remove();
      renderMsg("bot", "네트워크 오류가 발생했습니다. 잠시 후 다시 시도해주세요.", null);
    }
  }

  /* ── 초기화 ── */
  function clearChat() {
    sessionStorage.removeItem("chat-history");
    document.getElementById("chatMessages").innerHTML = "";
    renderWelcome();
  }

  const SUGGESTIONS = [
    { label: "💼 주요 프로젝트 3가지 알려줘", q: "주요 프로젝트 3가지 알려줘" },
    { label: "🛠 어떤 기술 스택을 쓰나요?", q: "어떤 기술 스택을 쓰나요?" },
    { label: "📧 연락은 어떻게 하나요?", q: "연락은 어떻게 하나요?" },
  ];

  function removeSuggestions() {
    const s = document.getElementById("chatSuggestions");
    if (s) s.remove();
  }

  function renderWelcome() {
    const box = document.getElementById("chatMessages");
    const div = document.createElement("div");
    div.className = "chat-msg bot";
    div.innerHTML = `<div class="chat-bubble">안녕하세요! 무엇이 궁금하신가요? 아래에서 골라도 좋아요. 😊</div>`;
    box.appendChild(div);
    // 추천 질문 칩 (빈 화면 방지)
    const sug = document.createElement("div");
    sug.className = "chat-suggestions";
    sug.id = "chatSuggestions";
    SUGGESTIONS.forEach(function (s) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chat-chip";
      b.textContent = s.label;
      b.addEventListener("click", function () { removeSuggestions(); sendMessage(s.q); });
      sug.appendChild(b);
    });
    box.appendChild(sug);
    box.scrollTop = box.scrollHeight;
  }

  function restoreHistory() {
    const history = loadHistory();
    if (history.length === 0) { renderWelcome(); return; }
    history.forEach(h => renderMsg(h.role, h.text, null));
  }

  /* ════════════════════════════════════════
     드래그 모듈 — FAB + 헤더 두 곳에서 동작
     ════════════════════════════════════════ */
  function initDrag(widget) {
    /* 모바일에서는 드래그 비활성화 — 위치는 CSS 고정값 사용 */
    if (isMobile()) return;

    const POS_KEY = "chat-widget-pos";
    let ox = 0, oy = 0;   // 드래그 시작 시 마우스 좌표
    let wx = 0, wy = 0;   // 드래그 시작 시 위젯 left/top
    let moved = false;     // 실제 이동 여부 (클릭 vs 드래그 구분)

    /* ── 위젯의 현재 left/top 읽기 ── */
    function getWidgetPos() {
      // style.left/top이 설정돼 있으면 그 값, 없으면 초기 위치 계산
      const l = parseFloat(widget.style.left);
      const t = parseFloat(widget.style.top);
      if (!isNaN(l) && !isNaN(t)) return { x: l, y: t };
      // 초기: right/bottom 기반 → 절대 좌표로 환산
      const r = parseFloat(widget.style.right) || 28;
      const b = parseFloat(widget.style.bottom) || 28;
      return {
        x: window.innerWidth  - widget.offsetWidth  - r,
        y: window.innerHeight - widget.offsetHeight - b,
      };
    }

    /* ── 저장된 위치 복원 (뷰포트 밖으로 나가지 않도록 클램핑) ── */
    try {
      const saved = JSON.parse(localStorage.getItem(POS_KEY));
      if (saved && typeof saved.x === "number") {
        const maxX = window.innerWidth  - widget.offsetWidth;
        const maxY = window.innerHeight - widget.offsetHeight;
        widget.style.left   = Math.max(0, Math.min(maxX, saved.x)) + "px";
        widget.style.top    = Math.max(0, Math.min(maxY, saved.y)) + "px";
        widget.style.right  = "auto";
        widget.style.bottom = "auto";
      }
    } catch {}

    /* ── 드래그 이동 핸들러 ── */
    function onMove(e) {
      const cx = e.touches ? e.touches[0].clientX : e.clientX;
      const cy = e.touches ? e.touches[0].clientY : e.clientY;
      const dx = cx - ox, dy = cy - oy;
      if (Math.abs(dx) + Math.abs(dy) > 3) moved = true;
      if (!moved) return;

      const nx = Math.max(0, Math.min(window.innerWidth  - widget.offsetWidth,  wx + dx));
      const ny = Math.max(0, Math.min(window.innerHeight - widget.offsetHeight, wy + dy));
      widget.style.left   = nx + "px";
      widget.style.top    = ny + "px";
      widget.style.right  = "auto";
      widget.style.bottom = "auto";
    }

    function onEnd() {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup",   onEnd);
      document.removeEventListener("touchmove", onMove);
      document.removeEventListener("touchend",  onEnd);
      widget.classList.remove("dragging");
      if (moved) {
        const pos = getWidgetPos();
        localStorage.setItem(POS_KEY, JSON.stringify(pos));
      }
    }

    /* ── 드래그 시작 공통 함수 ── */
    function startDrag(e) {
      moved = false;
      ox = e.touches ? e.touches[0].clientX : e.clientX;
      oy = e.touches ? e.touches[0].clientY : e.clientY;
      const pos = getWidgetPos();
      wx = pos.x;
      wy = pos.y;
      widget.classList.add("dragging");
      document.addEventListener("mousemove", onMove);
      document.addEventListener("mouseup",   onEnd);
      document.addEventListener("touchmove", onMove, { passive: true });
      document.addEventListener("touchend",  onEnd);
    }

    /* ① FAB 버튼으로 드래그 */
    const fab = document.getElementById("chatFab");
    fab.addEventListener("mousedown",  startDrag);
    fab.addEventListener("touchstart", startDrag, { passive: true });

    /* ② 팝업 헤더로 드래그 (버튼 제외) */
    const header = document.getElementById("chatHeader");
    header.addEventListener("mousedown", function (e) {
      if (e.target.closest("button")) return; // 닫기/초기화 버튼은 제외
      e.preventDefault();                     // 텍스트 선택 방지
      startDrag(e);
    });
    header.addEventListener("touchstart", function (e) {
      if (e.target.closest("button")) return;
      startDrag(e);
    }, { passive: true });

    /* ── 드래그 후 click 이벤트 차단 (FAB 토글 오작동 방지) ── */
    widget.addEventListener("click", function (e) {
      if (moved) { e.stopImmediatePropagation(); moved = false; }
    }, true);
  }

  /* ────────────────────────────────────────
     입력창 이벤트 바인딩 (위젯/페이지 공용)
     ──────────────────────────────────────── */
  function bindConversation(input, sendBtn, clearBtn) {
    /* ── 한국어 IME 이중 전송 방지 ──────────────────────────
       전략: keydown에서 IME 조합 중이면 '다음 Enter는 억제' 플래그 세팅
             keyup에서 플래그 없을 때만 실제 전송
       ─────────────────────────────────────────────────── */
    let imeActive = false;
    let suppressSend = false; // 다음 keyup Enter 억제 여부

    input.addEventListener("compositionstart", () => { imeActive = true; });
    input.addEventListener("compositionend",   () => { imeActive = false; });

    input.addEventListener("keydown", function (e) {
      if (e.key !== "Enter" || e.shiftKey) return;
      if (imeActive || e.isComposing) {
        // IME 확정용 Enter → 다음 keyup을 억제
        suppressSend = true;
        return;
      }
      // 일반 Enter → keyup에서 전송하도록 플래그 클리어
      suppressSend = false;
      e.preventDefault(); // 폼 제출 / 줄바꿈 방지
    });

    input.addEventListener("keyup", function (e) {
      if (e.key !== "Enter" || e.shiftKey) return;
      if (suppressSend) { suppressSend = false; return; }
      if (e.isComposing || imeActive) return;
      doSend();
    });

    sendBtn.addEventListener("click", doSend);
    if (clearBtn) clearBtn.addEventListener("click", clearChat);

    function doSend() {
      const q = input.value.trim();
      if (!q) return;
      input.value = "";
      sendMessage(q);
    }
  }

  /* ════════════════════════════════════════
     메인 초기화
     ════════════════════════════════════════ */
  document.addEventListener("DOMContentLoaded", function () {
    /* ── 페이지 모드: 모바일 전용 챗봇 전체 화면 (/chatbot/) ── */
    const pageRoot = document.getElementById("chatbot-page");
    if (pageRoot) {
      bindConversation(
        document.getElementById("chatInput"),
        document.getElementById("chatSend"),
        document.getElementById("chatClear"),
      );
      restoreHistory();
      return; // 플로팅 위젯·드래그·자동오픈 없음
    }

    /* ── 위젯 모드: 플로팅 팝업 (데스크톱) ── */
    buildWidget();

    const widget   = document.getElementById("chat-widget");
    const fab      = document.getElementById("chatFab");
    const panel    = document.getElementById("chatPanel");
    const input    = document.getElementById("chatInput");
    const sendBtn  = document.getElementById("chatSend");
    const closeBtn = document.getElementById("chatClose");
    const clearBtn = document.getElementById("chatClear");

    let isOpen = false;

    function openPanel() {
      isOpen = true;
      panel.classList.add("open");
      fab.classList.add("active");
      widget.classList.add("panel-open");
      document.getElementById("chatBadge").style.display = "none";
      localStorage.removeItem("chat-panel-hidden");
      // 모바일에서는 자동 포커스를 걸지 않는다 — 열자마자 키보드가 올라와
      // 입력창을 가리기 때문. 사용자가 입력창을 직접 탭하면 그때 키보드가 뜬다.
      if (!isMobile()) input.focus();
    }
    function closePanel() {
      isOpen = false;
      panel.classList.remove("open");
      fab.classList.remove("active");
      widget.classList.remove("panel-open");
      localStorage.setItem("chat-panel-hidden", "1");
    }

    /* 모바일·데스크톱 모두 팝업(모바일은 바텀시트)으로 오픈 — 페이지 이동 없음 */
    fab.addEventListener("click", () => {
      isOpen ? closePanel() : openPanel();
    });
    closeBtn.addEventListener("click", closePanel);

    bindConversation(input, sendBtn, clearBtn);

    restoreHistory();
    initDrag(widget);

    /* 자동 오픈: 데스크톱에서만 (모바일은 FAB 탭 → 페이지 이동) */
    if (!isMobile() && !localStorage.getItem("chat-panel-hidden")) {
      openPanel();
    }
  });
})();

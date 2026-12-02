(function () {
  "use strict";
  var C = window.NUVO_CONFIG || {}, WORKS = window.NUVO_WORKS || [];
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  /* portfolio: one grid, two tabs */
  var grid = $("#works"), tab = "web";
  function card(w) {
    var tag = '<span class="tag' + (w.tag === "עסק אמיתי" ? " real" : "") + '">' + esc(w.tag) + "</span>";
    var media, action = "";
    if (w.type === "video") {
      media = '<div class="media"><img src="' + esc(w.poster) + '" alt="תמונה מהסרטון של ' + esc(w.title) + '" loading="lazy"><button type="button" class="play" data-video="' + esc(w.video) + '" data-poster="' + esc(w.poster) + '" aria-label="ניגון הסרטון של ' + esc(w.title) + '"><span aria-hidden="true">▶</span></button></div>';
    } else {
      media = '<div class="media"><img src="' + esc(w.image) + '" alt="' + esc(w.alt) + '" loading="lazy"></div>';
      if (w.url) action = '<a class="pill pill-w" style="background:#0F1B3D;color:#fff" href="' + esc(w.url) + '" target="_blank" rel="noopener">' + esc(w.linkLabel || "לצפייה") + "</a>";
    }
    return '<article class="card">' + media + "<h3>" + esc(w.title) + tag + "</h3><p>" + esc(w.descriptor) + "</p>" + action + "</article>";
  }
  function render() {
    grid.innerHTML = WORKS.filter(function (w) { return w.type === tab; }).map(card).join("");
    $$("[role=tab]").forEach(function (b) { b.setAttribute("aria-selected", b.dataset.tab === tab ? "true" : "false"); });
    grid.setAttribute("aria-labelledby", "tab-" + tab);
  }
  grid.addEventListener("click", function (e) {
    var b = e.target.closest(".play"); if (!b) return;
    var media = b.parentNode;
    media.innerHTML = '<video controls autoplay playsinline poster="' + esc(b.dataset.poster) + '"><source src="' + esc(b.dataset.video) + '" type="video/mp4"></video>';
  });
  $$("[data-tab]").forEach(function (el) {
    el.addEventListener("click", function () { tab = el.dataset.tab; render(); });
  });
  render();

  /* contact */
  var text = "היי, ראיתי את האתר של Nuvo Studio ואשמח לשמוע פרטים והצעת מחיר.";
  $$("[data-wa]").forEach(function (a) {
    a.href = "https://wa.me/" + C.whatsapp + "?text=" + encodeURIComponent(text); a.target = "_blank"; a.rel = "noopener";
  });
  var mail = $("[data-mail]"); if (mail) mail.textContent = C.email;
  var ph = $("[data-phone]"); if (ph) ph.textContent = C.whatsappDisplay;
  var cp = $("[data-copy]");
  if (cp) cp.addEventListener("click", function () {
    function done() { cp.textContent = "הועתק"; setTimeout(function () { cp.textContent = "העתקת המייל"; }, 1800); }
    function fallback() { var r = document.createRange(); r.selectNodeContents(mail); var s = getSelection(); s.removeAllRanges(); s.addRange(r); done(); }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(C.email).then(done, fallback); else fallback();
  });

  /* entrance, once */
  var els = $$(".rise");
  var io = "IntersectionObserver" in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
  }, { threshold: 0.12 }) : null;
  els.forEach(function (el, i) { el.style.setProperty("--d", (i % 4) * 70 + "ms"); if (io) io.observe(el); else el.classList.add("in"); });
})();

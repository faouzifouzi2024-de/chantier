/* ==========================================================================
   PREVENTIS — interactions (JavaScript vanilla, aucune dépendance)
   ========================================================================== */
(function () {
  "use strict";

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const $  = (sel, ctx = document) => ctx.querySelector(sel);
  const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  /* ------------------------------------------------------------------ *
   *  1. En-tête collant + barre de progression + lien actif
   * ------------------------------------------------------------------ */
  const header = $("#header");
  const scrollBar = $("#scrollBar");
  const toTop = $("#toTop");
  const navLinks = $$("[data-nav]");
  const sections = navLinks
    .map((a) => document.getElementById(a.getAttribute("href").slice(1)))
    .filter(Boolean);

  function onScroll() {
    const y = window.scrollY;
    header.classList.toggle("is-stuck", y > 40);
    toTop.classList.toggle("is-visible", y > window.innerHeight * 0.9);

    const max = document.documentElement.scrollHeight - window.innerHeight;
    scrollBar.style.width = (max > 0 ? (y / max) * 100 : 0) + "%";
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  if ("IntersectionObserver" in window) {
    const navObs = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (!e.isIntersecting) return;
          navLinks.forEach((a) =>
            a.classList.toggle("is-active", a.getAttribute("href") === "#" + e.target.id)
          );
        });
      },
      { rootMargin: "-45% 0px -50% 0px" }
    );
    sections.forEach((s) => navObs.observe(s));
  }

  toTop.addEventListener("click", () =>
    window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" })
  );

  /* ------------------------------------------------------------------ *
   *  2. Menu mobile
   * ------------------------------------------------------------------ */
  const burger = $("#burger");
  const nav = $("#nav");
  function closeNav() {
    nav.classList.remove("is-open");
    burger.setAttribute("aria-expanded", "false");
    burger.setAttribute("aria-label", "Ouvrir le menu");
    document.body.classList.remove("nav-open");
  }
  burger.addEventListener("click", () => {
    const open = !nav.classList.contains("is-open");
    nav.classList.toggle("is-open", open);
    burger.setAttribute("aria-expanded", String(open));
    burger.setAttribute("aria-label", open ? "Fermer le menu" : "Ouvrir le menu");
    document.body.classList.toggle("nav-open", open);
  });
  $$(".nav a").forEach((a) => a.addEventListener("click", closeNav));
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && nav.classList.contains("is-open")) closeNav();
  });

  /* ------------------------------------------------------------------ *
   *  3. Apparition au défilement
   * ------------------------------------------------------------------ */
  const revealEls = $$("[data-reveal]");
  revealEls.forEach((el) => {
    const d = el.getAttribute("data-delay");
    if (d) el.style.setProperty("--rd", d);
  });

  if (reduceMotion || !("IntersectionObserver" in window)) {
    revealEls.forEach((el) => el.classList.add("is-in"));
  } else {
    const revObs = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (!e.isIntersecting) return;
          e.target.classList.add("is-in");
          revObs.unobserve(e.target);
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -8% 0px" }
    );
    revealEls.forEach((el) => revObs.observe(el));
  }

  /* ------------------------------------------------------------------ *
   *  4. Compteurs animés
   * ------------------------------------------------------------------ */
  function animateCount(el) {
    const target = parseFloat(el.dataset.count || "0");
    const dur = 1500;
    const start = performance.now();
    const fmt = (v) => (target >= 1000 ? Math.round(v).toLocaleString("fr-FR") : Math.round(v));
    if (reduceMotion) {
      el.textContent = fmt(target);
      return;
    }
    function tick(now) {
      const p = clamp((now - start) / dur, 0, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = fmt(target * eased);
      if (p < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  const counters = $$("[data-count]");
  if ("IntersectionObserver" in window) {
    const cObs = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (!e.isIntersecting) return;
          animateCount(e.target);
          cObs.unobserve(e.target);
        });
      },
      { threshold: 0.6 }
    );
    counters.forEach((c) => cObs.observe(c));
  } else {
    counters.forEach(animateCount);
  }

  /* ------------------------------------------------------------------ *
   *  5. Parallaxe douce + halo du hero
   * ------------------------------------------------------------------ */
  const parallaxEls = $$("[data-parallax]");
  let ticking = false;

  function parallax() {
    const vh = window.innerHeight;
    parallaxEls.forEach((el) => {
      const rect = el.parentElement.getBoundingClientRect();
      if (rect.bottom < -200 || rect.top > vh + 200) return;
      const speed = parseFloat(el.dataset.parallax) || 0.08;
      const offset = (rect.top + rect.height / 2 - vh / 2) * -speed;
      el.style.transform = `translate3d(0,${offset.toFixed(1)}px,0)`;
    });
    ticking = false;
  }

  if (!reduceMotion && parallaxEls.length) {
    window.addEventListener(
      "scroll",
      () => {
        if (!ticking) {
          ticking = true;
          requestAnimationFrame(parallax);
        }
      },
      { passive: true }
    );
    parallax();
  }

  const heroGlow = $("#heroGlow");
  const hero = $(".hero");
  if (heroGlow && hero && !reduceMotion && window.matchMedia("(pointer:fine)").matches) {
    hero.addEventListener("pointermove", (e) => {
      const r = hero.getBoundingClientRect();
      const x = ((e.clientX - r.left) / r.width - 0.5) * 60;
      const y = ((e.clientY - r.top) / r.height - 0.5) * 50;
      heroGlow.style.setProperty("--gx", x.toFixed(1) + "px");
      heroGlow.style.setProperty("--gy", y.toFixed(1) + "px");
    });
  }

  /* ------------------------------------------------------------------ *
   *  6. Inclinaison 3D + lumière qui suit la souris
   * ------------------------------------------------------------------ */
  if (!reduceMotion && window.matchMedia("(pointer:fine)").matches) {
    $$("[data-tilt]").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width;
        const py = (e.clientY - r.top) / r.height;
        el.style.setProperty("--mx", px * 100 + "%");
        el.style.setProperty("--my", py * 100 + "%");
        el.style.transform =
          `perspective(900px) rotateX(${((0.5 - py) * 5).toFixed(2)}deg) ` +
          `rotateY(${((px - 0.5) * 6).toFixed(2)}deg) translateY(-4px)`;
      });
      el.addEventListener("pointerleave", () => {
        el.style.transform = "";
      });
    });
  }

  /* ------------------------------------------------------------------ *
   *  7. Carrousel de témoignages
   * ------------------------------------------------------------------ */
  const quotes = $$("[data-quote]");
  const dots = $$("[data-quote-dot]");
  let qIndex = 0;
  let qTimer = null;

  function showQuote(i) {
    qIndex = (i + quotes.length) % quotes.length;
    quotes.forEach((q, k) => q.classList.toggle("is-active", k === qIndex));
    dots.forEach((d, k) => d.classList.toggle("is-active", k === qIndex));
  }
  function autoQuote() {
    if (reduceMotion) return;
    clearInterval(qTimer);
    qTimer = setInterval(() => showQuote(qIndex + 1), 7000);
  }
  if (quotes.length) {
    $("[data-quote-prev]").addEventListener("click", () => { showQuote(qIndex - 1); autoQuote(); });
    $("[data-quote-next]").addEventListener("click", () => { showQuote(qIndex + 1); autoQuote(); });
    dots.forEach((d, k) =>
      d.addEventListener("click", () => { showQuote(k); autoQuote(); })
    );
    autoQuote();
    const stage = $(".quotes");
    if (stage) {
      stage.addEventListener("pointerenter", () => clearInterval(qTimer));
      stage.addEventListener("pointerleave", autoQuote);
    }
  }

  /* ------------------------------------------------------------------ *
   *  8. Lightbox vidéo
   * ------------------------------------------------------------------ */
  const lb = $("#lightbox");
  const lbVideo = $("#lbVideo");
  const lbTitle = $("#lbTitle");
  const lbRisk = $("#lbRisk");
  const lbCount = $("#lbCount");
  const lbDots = $("#lbDots");
  const lbPlay = $("#lbPlay");
  const lbMute = $("#lbMute");
  const lbLoading = $("#lbLoading");
  const clips = $$(".clip__btn");
  let lbIndex = 0;
  let lastFocus = null;

  const ICON_PLAY = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M6 4.5v11l9-5.5-9-5.5Z" fill="currentColor"/></svg>';
  const ICON_PAUSE = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7 5v10M13 5v10" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>';
  const ICON_MUTE = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 8h3l4-3v10l-4-3H4V8Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="m14 8 3 4m0-4-3 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>';
  const ICON_SOUND = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 8h3l4-3v10l-4-3H4V8Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M13.5 7.5a3.6 3.6 0 0 1 0 5M15.8 5.4a6.6 6.6 0 0 1 0 9.2" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>';

  lbDots.innerHTML = clips
    .map((_, i) => `<button type="button" data-lb-dot="${i}" aria-label="Clip ${i + 1}"></button>`)
    .join("");
  const lbDotEls = $$("[data-lb-dot]");

  function loadClip(i) {
    lbIndex = (i + clips.length) % clips.length;
    const btn = clips[lbIndex];
    lbLoading.classList.add("is-on");
    lbVideo.poster = btn.dataset.poster;
    lbVideo.src = btn.dataset.video;
    lbVideo.load();
    lbTitle.textContent = btn.dataset.title;
    lbRisk.textContent = btn.dataset.risk;
    lbCount.textContent = lbIndex + 1 + " / " + clips.length;
    lbDotEls.forEach((d, k) => d.classList.toggle("is-active", k === lbIndex));
    const playing = lbVideo.play();
    if (playing) playing.catch(() => {});
  }

  function openLb(i) {
    lastFocus = document.activeElement;
    lb.hidden = false;
    document.body.style.overflow = "hidden";
    requestAnimationFrame(() => lb.classList.add("is-open"));
    loadClip(i);
    $("#lbPlay").focus({ preventScroll: true });
  }

  function closeLb() {
    lb.classList.remove("is-open");
    lbVideo.pause();
    document.body.style.overflow = "";
    setTimeout(() => {
      lb.hidden = true;
      lbVideo.removeAttribute("src");
      lbVideo.load();
    }, 320);
    if (lastFocus) lastFocus.focus({ preventScroll: true });
  }

  clips.forEach((btn, i) => btn.addEventListener("click", () => openLb(i)));
  $$("[data-lb-close]").forEach((b) => b.addEventListener("click", closeLb));
  $("#lbPrev").addEventListener("click", () => loadClip(lbIndex - 1));
  $("#lbNext").addEventListener("click", () => loadClip(lbIndex + 1));
  lbDotEls.forEach((d, i) => d.addEventListener("click", () => loadClip(i)));

  lbVideo.addEventListener("loadeddata", () => lbLoading.classList.remove("is-on"));
  lbVideo.addEventListener("waiting", () => lbLoading.classList.add("is-on"));
  lbVideo.addEventListener("playing", () => {
    lbLoading.classList.remove("is-on");
    lbPlay.innerHTML = ICON_PAUSE;
    lbPlay.setAttribute("aria-label", "Mettre en pause");
  });
  lbVideo.addEventListener("pause", () => {
    lbPlay.innerHTML = ICON_PLAY;
    lbPlay.setAttribute("aria-label", "Lire la vidéo");
  });

  lbPlay.addEventListener("click", () => {
    if (lbVideo.paused) lbVideo.play().catch(() => {});
    else lbVideo.pause();
  });

  lbMute.addEventListener("click", () => {
    lbVideo.muted = !lbVideo.muted;
    lbMute.innerHTML = lbVideo.muted ? ICON_MUTE : ICON_SOUND;
    lbMute.setAttribute("aria-label", lbVideo.muted ? "Activer le son" : "Couper le son");
  });
  lbMute.innerHTML = ICON_MUTE;
  lbPlay.innerHTML = ICON_PLAY;

  lbVideo.addEventListener("click", () => {
    if (lbVideo.paused) lbVideo.play().catch(() => {});
    else lbVideo.pause();
  });

  // clavier : échap, flèches, focus piégé
  document.addEventListener("keydown", (e) => {
    if (lb.hidden) return;
    if (e.key === "Escape") { closeLb(); return; }
    if (e.key === "ArrowRight") { loadClip(lbIndex + 1); return; }
    if (e.key === "ArrowLeft") { loadClip(lbIndex - 1); return; }
    if (e.key === " ") {
      e.preventDefault();
      lbPlay.click();
      return;
    }
    if (e.key === "Tab") {
      const focusables = $$("button, a[href], video, [tabindex]:not([tabindex='-1'])", lb)
        .filter((el) => el.offsetParent !== null);
      if (!focusables.length) return;
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
  });

  /* ------------------------------------------------------------------ *
   *  9. Formulaire (démo, sans envoi réseau)
   * ------------------------------------------------------------------ */
  const form = $("#contactForm");
  if (form) {
    const ok = $("#formOk");
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      let valid = true;
      $$("input[required], textarea[required]", form).forEach((input) => {
        const field = input.closest(".field");
        const bad = !input.value.trim() || (input.type === "email" && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(input.value));
        field.classList.toggle("is-error", bad);
        if (bad) valid = false;
      });
      if (!valid) {
        const first = $(".field.is-error input, .field.is-error textarea", form);
        if (first) first.focus();
        return;
      }
      ok.hidden = false;
      form.reset();
      setTimeout(() => { ok.hidden = true; }, 7000);
    });
    $$("input, textarea", form).forEach((input) =>
      input.addEventListener("input", () => input.closest(".field").classList.remove("is-error"))
    );
  }

  /* ------------------------------------------------------------------ *
   *  10. Divers
   * ------------------------------------------------------------------ */
  const year = $("#year");
  if (year) year.textContent = new Date().getFullYear();

  // ne pas garder le menu ouvert si on repasse en desktop
  window.addEventListener("resize", () => {
    if (window.innerWidth > 860) closeNav();
  });
})();

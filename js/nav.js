/* =========================================================================
   NAV MENU — burger panel for the <=1080px band. The panel re-lays-out the
   same link and CTA nodes used on desktop; nothing is duplicated.
   ========================================================================= */
(function (Eventora) {
  'use strict';

  var nav, burger, menu;
  var prefetched = new Set();

  function prefetch(anchor) {
    if (!anchor || anchor.hasAttribute('download') ||
        (navigator.connection && navigator.connection.saveData)) return;
    var url = new URL(anchor.href, location.href);
    if (url.origin !== location.origin || !url.pathname.endsWith('.html')) return;
    if (url.pathname === location.pathname && url.search === location.search) return;
    url.hash = '';
    if (prefetched.has(url.href)) return;
    prefetched.add(url.href);
    var hint = document.createElement('link');
    hint.rel = 'prefetch';
    hint.href = url.href;
    document.head.appendChild(hint);
  }

  function warmNavigation() {
    function warmLinks() {
      nav.querySelectorAll('a[href]').forEach(prefetch);
    }
    // Warm HTML after the current page loads so its assets take priority.
    if (document.readyState === 'complete') warmLinks();
    else window.addEventListener('load', warmLinks, { once: true });

    // A user can point at or focus a link before the page finishes loading.
    function onIntent(e) { prefetch(e.target.closest('a[href]')); }
    nav.addEventListener('pointerover', onIntent);
    nav.addEventListener('focusin', onIntent);
  }

  function isOpen() { return nav.classList.contains('open'); }

  function setOpen(open, returnFocus) {
    if (!nav) return;
    nav.classList.toggle('open', open);
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Closes menu' : 'Opens menu');
    if (!open && returnFocus) burger.focus();
  }

  Eventora.nav = {
    init: function () {
      nav = document.getElementById('nav');
      burger = document.getElementById('burger');
      menu = document.getElementById('navmenu');
      if (!nav || !burger || !menu) return;
      warmNavigation();

      burger.addEventListener('click', function (e) {
        e.stopPropagation();
        setOpen(!isOpen(), false);
      });

      // Any link or CTA click inside the panel closes it.
      menu.addEventListener('click', function (e) {
        if (e.target.closest('a') && isOpen()) setOpen(false, false);
      });

      // Outside click closes.
      document.addEventListener('click', function (e) {
        if (isOpen() && !nav.contains(e.target)) setOpen(false, false);
      });

      // Tabbing out of the open panel closes it, so it never floats over the
      // page while keyboard focus is elsewhere. (relatedTarget is null for
      // pointer clicks on non-focusable panel areas — those keep it open.)
      nav.addEventListener('focusout', function (e) {
        if (isOpen() && e.relatedTarget && !nav.contains(e.relatedTarget)) setOpen(false, false);
      });

      // Escape closes and returns focus to the burger.
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && isOpen()) setOpen(false, true);
      });
    },
    open: function () { setOpen(true, false); },
    close: function (returnFocus) { if (nav && isOpen()) setOpen(false, !!returnFocus); },
    isOpen: function () { return !!nav && isOpen(); }
  };
})(window.Eventora);
